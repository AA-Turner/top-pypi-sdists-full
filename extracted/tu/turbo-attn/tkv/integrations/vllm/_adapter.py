# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"vLLM adapter and helpers for engine boot."

from __future__ import annotations

import dataclasses
import inspect
import re
from collections.abc import Callable
from typing import Any

from tkv.engine import (
    BootPlan,
    BudgetModel,
    DeploymentShape,
    EngineCaps,
    LayerFacts,
    OProjTarget,
    Phase,
    Requested,
)
from tkv.errors import TkvConfigError

#: Layer kinds are compared by their ``value``; the only one served.
_DECODER = "decoder"


def _index_from_name(name: str) -> int:
    """The layer index in a vLLM layer name (``model.layers.7.self_attn.attn``):
    the first numeric path component, 0 when there is none."""
    match = re.search(r"(?:^|\.)(\d+)(?:\.|$)", name or "")
    return int(match.group(1)) if match else 0


def impl_layer_id(impl: Any, layer_name: str | None = None) -> int:
    """The id a layer is known by: the index the engine injected into the impl, or
    the one its name carries."""
    idx = getattr(impl, "_layer_idx", None)
    if idx is not None:
        return int(idx)
    return _index_from_name(layer_name or getattr(impl, "_layer_name", "") or "")


def impl_facts(impl: Any, layer_name: str | None = None) -> LayerFacts:
    """One :class:`TkvAttentionImpl` as :class:`~tkv.engine.LayerFacts`."""
    name = layer_name or getattr(impl, "_layer_name", None) or ""
    share = getattr(impl, "kv_sharing_target_layer_name", None)
    slopes = getattr(impl, "alibi_slopes", None)
    attn_type = getattr(impl, "attn_type", None)
    return LayerFacts(
        layer_id=impl_layer_id(impl, name),
        num_q_heads=int(getattr(impl, "num_heads", 0) or 0),
        num_kv_heads=int(getattr(impl, "num_kv_heads", 0) or 0),
        head_dim=int(getattr(impl, "head_size", 0) or 0),
        sliding_window=getattr(impl, "_sliding_window_scalar", None) or None,
        kv_shared_from=None if share is None else _index_from_name(share),
        has_alibi=slopes is not None and len(slopes) > 0,
        logits_soft_cap=float(getattr(impl, "logits_soft_cap", 0.0) or 0.0),
        attn_type=str(getattr(attn_type, "value", attn_type))
        if attn_type is not None
        else _DECODER,
    )


def init_facts(
    *,
    num_heads: int,
    head_size: int,
    num_kv_heads: int | None,
    alibi_slopes: Any,
    logits_soft_cap: Any,
    attn_type: Any,
    layer_idx: int | None = None,
) -> LayerFacts:
    "Extract layer facts from attention constructor arguments."
    return LayerFacts(
        layer_id=layer_idx or 0,
        num_q_heads=int(num_heads),
        num_kv_heads=int(num_kv_heads or num_heads),
        head_dim=int(head_size),
        has_alibi=alibi_slopes is not None and len(alibi_slopes) > 0,
        logits_soft_cap=float(logits_soft_cap or 0.0),
        attn_type=str(getattr(attn_type, "value", attn_type))
        if attn_type is not None
        else _DECODER,
    )


def constructor_argument(cls: type, args: tuple, kwargs: dict, name: str) -> Any:
    """The value a caller passed ``cls.__init__`` as ``name``, positionally or by
    keyword; ``None`` when it was left to the default."""
    if name in kwargs:
        return kwargs[name]
    params = list(inspect.signature(cls.__init__).parameters.values())[1:]
    for index, param in enumerate(params):
        if param.name == name and param.kind is param.POSITIONAL_OR_KEYWORD:
            return args[index] if index < len(args) else None
    return None


def mla_init_facts(cls: type, args: tuple, kwargs: dict, *, route: str) -> LayerFacts:
    "Extract layer facts from MLA constructor arguments for a route."
    return dataclasses.replace(
        init_facts(
            num_heads=constructor_argument(cls, args, kwargs, "num_heads") or 0,
            head_size=constructor_argument(cls, args, kwargs, "head_size") or 0,
            num_kv_heads=constructor_argument(cls, args, kwargs, "num_kv_heads"),
            alibi_slopes=constructor_argument(cls, args, kwargs, "alibi_slopes"),
            logits_soft_cap=constructor_argument(cls, args, kwargs, "logits_soft_cap"),
            attn_type=constructor_argument(cls, args, kwargs, "attn_type"),
        ),
        unscored_route=route,
    )


def engine_requests(vllm_config: Any) -> Requested:
    "Report engine requests unsupported by the codec path."
    if vllm_config is None:
        return Requested()
    pc = getattr(vllm_config, "parallel_config", None)
    context = None
    for attr, label in (
        ("decode_context_parallel_size", "decode context parallelism (DCP)"),
        ("prefill_context_parallel_size", "prefill context parallelism (PCP)"),
    ):
        size = int(getattr(pc, attr, 1) or 1)
        if size > 1:
            context = f"{label} (engine {attr}={size})"
            break
    return Requested(
        context_parallel=context,
        remedy="Set it to 1 and shard with tensor or pipeline parallelism.",
    )


def find_owned_attn_parent(model: Any, inst: Any) -> tuple[Any, str | None]:
    "Find the attention block owning an implementation by identity."
    named_modules = getattr(model, "named_modules", None)
    if not callable(named_modules):
        return None, None
    by_name: dict[str, Any] = {}
    for name, mod in named_modules():
        by_name[name] = mod
        if getattr(mod, "impl", None) is not inst:
            continue
        parent_name = name.rsplit(".", 1)[0] if "." in name else ""
        return by_name.get(parent_name), parent_name
    return None, None


class VllmAdapter:
    "Engine adapter for a vLLM worker."

    caps = EngineCaps(
        phases=frozenset({Phase.CONFIG, Phase.MODEL_LOADED, Phase.KV_READY}),
        budget_model=BudgetModel.BYTES,
        ring_layouts=frozenset({"lanes"}),
        # stage_for_forward runs inside graph capture. It cannot seed the
        # importance pool from Q/K with a host pass over the prompt lengths.
        ring_slots_only=True,
        sliding_window=True,
        kv_sharing=True,
        tree_speculation=True,
        pipeline_parallel=True,
        calibration_bootstrap=True,
    )

    def __init__(self, binder: Callable[[str, Any], None] | None = None) -> None:
        self.vllm_config: Any = None
        self.roots: list[tuple[str, Any]] = []
        self._binder = binder
        self._impls: dict[int, Any] = {}

    def attach(self, vllm_config: Any, model: Any) -> None:
        """The worker's config and target model; replaces the target root."""
        self.vllm_config = vllm_config
        self.roots = [r for r in self.roots if r[0] != "target"]
        self.roots.insert(0, ("target", model))

    def attach_draft(self, model: Any) -> None:

        self.roots = [r for r in self.roots if r[0] != "draft"] + [("draft", model)]

    def _need_config(self) -> Any:
        if self.vllm_config is None:
            raise TkvConfigError(
                "VllmAdapter has no engine config: the shape and layers exist from "
                "on_model_loaded on, not during plugin registration"
            )
        return self.vllm_config

    def modules(self) -> list[tuple[Any, Any]]:
        """``(module, impl)`` for every codec attention layer of the target model."""
        # Imported here: the impl imports this module for its boot plan.
        from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

        model = dict(self.roots).get("target")
        if model is None:
            return []
        return [
            (m, i)
            for m in model.modules()
            if isinstance(i := getattr(m, "impl", None), TkvAttentionImpl)
            and getattr(i, "_bypass", None) is None
        ]

    def shape(self) -> DeploymentShape:
        vc = self._need_config()
        mc, pc, sc = vc.model_config, vc.parallel_config, vc.scheduler_config
        spec = getattr(vc, "speculative_config", None)
        k = int(getattr(spec, "num_speculative_tokens", 0) or 0) if spec is not None else 0
        cc = getattr(vc, "compilation_config", None)
        capture = int(getattr(cc, "max_cudagraph_capture_size", 0) or 0)
        return DeploymentShape(
            num_layers=len(self.modules()) or int(mc.get_num_layers(pc)),
            num_q_heads=int(mc.get_num_attention_heads(pc)),
            num_kv_heads=int(mc.get_num_kv_heads(pc)),
            head_dim=int(mc.get_head_size()),
            page_size=int(vc.cache_config.block_size),
            max_model_len=int(mc.max_model_len),
            max_num_seqs=int(sc.max_num_seqs),
            max_num_batched_tokens=int(sc.max_num_batched_tokens),
            draft_tokens=1 + k if spec is not None else 0,
            max_capture_rows=capture * (1 + k) if capture else None,
        )

    def layers(self) -> list[LayerFacts]:
        out = []
        for module, impl in self.modules():
            facts = impl_facts(impl, getattr(module, "layer_name", None))
            self._impls[facts.layer_id] = impl
            out.append(facts)
        return sorted(out, key=lambda f: f.layer_id)

    def remember(self, impl: Any) -> LayerFacts:
        "Record an implementation's facts for later lookup."
        facts = impl_facts(impl)
        self._impls[facts.layer_id] = impl
        return facts

    def locate_o_proj(self, layer: LayerFacts) -> OProjTarget | None:
        impl = self._impls.get(layer.layer_id)
        if impl is None:
            self.layers()
            impl = self._impls.get(layer.layer_id)
        if impl is None:
            return None
        for _, root in self.roots:
            block, _ = find_owned_attn_parent(root, impl)
            o_proj = getattr(block, "o_proj", None)
            if o_proj is not None:
                return OProjTarget(
                    o_proj,
                    num_heads=int(impl.num_heads),
                    head_size=int(impl.head_size),
                    gated=bool(getattr(block, "attn_output_gate", False)),
                )
        return None

    def pay(self, nbytes: int, *, label: str) -> int:
        "Book nonnegative bytes allocated by tkv."
        if nbytes < 0:
            raise TkvConfigError(f"pay({nbytes}, label={label!r}): bytes must be non-negative")
        return int(nbytes)

    def bind_cache_dtype(self, name: str, torch_dtype: Any) -> None:
        if self._binder is None:
            raise TkvConfigError("VllmAdapter was built without a registry binder")
        self._binder(name, torch_dtype)


_PLAN: BootPlan | None = None


def _bind_cache_dtype(name: str, torch_dtype: Any) -> None:
    "Bind a cache dtype name to a torch dtype via upstream register_kv_cache_dtype."
    try:
        from vllm.config.cache import register_kv_cache_dtype
        from vllm.v1.kv_cache_interface import KVQuantMode

        _dtype_name = name
        _storage_dtype = torch_dtype

        @register_kv_cache_dtype(_dtype_name)
        class _TkvKVCacheDTypeHandler:
            name = _dtype_name

            def torch_dtype(self):
                return _storage_dtype

            def quant_mode(self):
                # TKV manages its own packed storage and kernels; NONE avoids
                # triggering vLLM's generic FP8 attention/scale code paths
                # while keeping the handler registered for plugin detection.
                return KVQuantMode.NONE

        return
    except ImportError:
        pass
    try:
        from vllm.config.cache import register_cache_dtype

        register_cache_dtype(name, torch_dtype)
        return
    except ImportError:
        pass
    import typing

    import vllm.config.cache as cache_mod
    import vllm.utils.torch_utils as tu

    orig_type = typing.get_args(cache_mod.CacheDType)
    if name not in orig_type:
        cache_mod.CacheDType = typing.Literal[orig_type + (name,)]
    tu.STR_DTYPE_TO_TORCH_DTYPE[name] = torch_dtype


def boot_plan() -> BootPlan:
    "Return this process's boot plan."
    global _PLAN
    if _PLAN is None:
        _PLAN = BootPlan(VllmAdapter(binder=_bind_cache_dtype), engine="vLLM")
        _PLAN.enter(Phase.CONFIG)
    return _PLAN


def reset_boot_plan() -> None:
    "Reset this process's boot plan."
    global _PLAN
    _PLAN = None
