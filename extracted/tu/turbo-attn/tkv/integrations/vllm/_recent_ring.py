# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"vLLM integration for reserving, attaching, and staging recent rings."

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from tkv.engine import BootPlan, MemoryReport, plan_memory, ring_layer_shapes
from tkv.integrations.vllm._adapter import impl_facts
from tkv.integrations.vllm._vllm_compat import get_logger
from tkv.integrations.vllm.bit_allocation import _get_tq_k_bit_width, _get_tq_v_bit_width
from tkv.runtime.attend.engine_prewarm import int8_prefill_requested
from tkv.runtime.memory_plan import held_now

logger = get_logger(__name__)


def _tkv_modules(model: Any):
    """``(module, impl)`` for every attention layer served by a codec
    :class:`TkvAttentionImpl`."""
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

    for module in model.modules():
        impl = getattr(module, "impl", None)
        if isinstance(impl, TkvAttentionImpl) and getattr(impl, "_bypass", None) is None:
            yield module, impl


def owner_of(module: Any, impl: Any) -> str:
    """The layer whose KV (and ring rows) ``module`` reads."""
    return impl.kv_sharing_target_layer_name or module.layer_name


def _refused_engine(vllm_config: Any) -> str | None:
    if str(getattr(vllm_config.cache_config, "cache_dtype", "")) != "tkv":
        return "kv-cache-dtype is not tkv"
    if getattr(vllm_config, "kv_transfer_config", None) is not None:
        return "a KV connector writes KV without a forward"
    return None


def kv_budget_bytes(vllm_config: Any) -> int | None:
    "Return the estimated KV-cache memory budget, if available."
    cc = vllm_config.cache_config
    explicit = getattr(cc, "kv_cache_memory_bytes", None)
    if explicit:
        return int(explicit)
    try:
        import torch

        if not torch.cuda.is_available():
            return None
        total = torch.cuda.get_device_properties(torch.cuda.current_device()).total_memory
        share = float(getattr(cc, "gpu_memory_utilization", 0.0) or 0.0)
        budget = int(total * share) - int(torch.cuda.memory_allocated())
    except Exception:  # a probe, never a boot failure
        return None
    return budget if budget > 0 else None


def predicted_groups(worker: Any) -> list[list[str]] | None:
    "Predict the layers in each vLLM KV-cache group."
    try:
        specs = dict(worker.model_runner.get_kv_cache_spec())
        try:
            from vllm.v1.core.kv_cache_planning import get_global_kv_cache_groups
        except ImportError:  # vLLM before the planning module split
            from vllm.v1.core.kv_cache_utils import get_kv_cache_groups

            groups = get_kv_cache_groups(worker.vllm_config, specs)
        else:
            groups = get_global_kv_cache_groups(worker.vllm_config, [specs])
        return [list(g.layer_names) for g in groups]
    except Exception as e:  # a prediction, never a boot failure
        logger.info("TKV recent ring: KV cache groups not predicted (%s).", e)
        return None


def _slot_spaces(
    shapes: Mapping[str, tuple[int, int]], groups: Sequence[Sequence[str]] | None
) -> list[dict[str, tuple[int, int]]]:
    """``shapes`` split by KV cache group, the groups with no ring layer left
    out; one space when the groups are not known."""
    if groups is None:
        return [dict(shapes)] if shapes else []
    spaces = [{n: shapes[n] for n in g if n in shapes} for g in groups]
    return [sp for sp in spaces if sp]


def book_memory(
    plan: BootPlan,
    *,
    device: Any = None,
    kv_groups: Sequence[Sequence[str]] | None = None,
) -> MemoryReport:
    "Plan and allocate memory held outside vLLM's KV pool."
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

    TkvAttentionImpl._tkv_recent_rings = []
    adapter = plan.adapter
    vc = adapter.vllm_config
    # Layers that read another's KV own no rows; their owners' rows serve them.
    layers = [
        (module.layer_name, impl_facts(impl, module.layer_name), (impl._k_bw, impl._v_bw))
        for module, impl in adapter.modules()
        if impl.kv_sharing_target_layer_name is None
    ]
    spaces = _slot_spaces(ring_layer_shapes(layers), kv_groups)
    int8 = int8_prefill_requested() and str(getattr(vc.cache_config, "cache_dtype", "")) == "tkv"
    report = plan_memory(
        plan,
        ring_layers=spaces[0] if spaces else {},
        extra_ring_layers=spaces[1:],
        ring_max_tokens=int(vc.scheduler_config.max_num_batched_tokens),
        ring_off=_refused_engine(vc),
        # Read after the arenas are reserved: the budget is what is left of the
        # device's share once the weights and tkv's arenas are in.
        kv_budget_bytes=lambda: kv_budget_bytes(vc),
        int8_bits=(int(_get_tq_k_bit_width()), int(_get_tq_v_bit_width())) if int8 else (8, 8),
        int8_prefill=int8,
    )
    if device is None:
        import torch

        device = torch.device("cuda", torch.cuda.current_device())
    _allocate_rings([r for r in report.rings if r is not None], vc, device)
    # vLLM's logger shows INFO; the shared report's (``tkv.engine.boot``) does not
    # reach this engine's console, so the engine says what is held itself.
    logger.info(
        "TKV memory outside the KV pool (before the profile): %s",
        held_now(device, rings=TkvAttentionImpl._tkv_recent_rings).describe(),
    )
    return report


def _allocate_rings(ring_plans: Sequence[Any], vc: Any, device: Any) -> None:
    """Allocate the planned rings before vLLM profiles memory, so the profiler
    counts them as used."""
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl
    from tkv.kernels.loaders.ring import CHUNK

    # The stage keys on the attention kernel's block, which a hybrid model can
    # split below the cache block; attach_recent_ring sets it from the cache.
    block = int(vc.cache_config.block_size)
    for ring_plan in ring_plans:
        ring = ring_plan.allocate(device=device, page_size=block if block % CHUNK == 0 else CHUNK)
        TkvAttentionImpl._tkv_recent_rings.append(ring)
        logger.info(
            "TKV recent ring: reserved %.2f MiB (w=%d, %d lanes of %d engine sequences, %d ring "
            "layers), counted before the KV pool is sized.",
            ring.nbytes / 2**20,
            ring_plan.w,
            ring_plan.lanes,
            int(vc.scheduler_config.max_num_seqs),
            len(ring.layers),
        )


def _actual_groups(runner: Any) -> list[set[str]] | None:
    """The layers of each KV cache group the runner formed, or None when it
    does not say how layers are grouped."""
    cfg = getattr(runner, "kv_cache_config", None)
    groups = getattr(cfg, "kv_cache_groups", None)
    if not groups:
        return None
    return [set(getattr(g, "layer_names", ()) or ()) for g in groups]


def _claim_group(ring: Any, groups: list[set[str]], taken: set[int]) -> int | None:
    """The group, not yet claimed by another ring, that holds most of ``ring``'s
    owners; None when it holds none of them."""
    best, best_n = None, 0
    for i, g in enumerate(groups):
        n = len(set(ring.layers) & g)
        if i not in taken and n > best_n:
            best, best_n = i, n
    return best


def _kv_block_size(module: Any) -> int | None:
    kv = getattr(module, "kv_cache", None)
    if isinstance(kv, (list, tuple)) and kv:
        kv = kv[0]
    shape = getattr(kv, "shape", None)
    return int(shape[1]) if shape is not None and len(shape) >= 2 else None


def attach_recent_ring(worker: Any, model: Any) -> None:
    """Attach the reserved rings to their layers' cores and compile their stage
    (``on_kv_cache_initialized``, before the warm-tune)."""
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

    rings = list(getattr(TkvAttentionImpl, "_tkv_recent_rings", ()))
    if not rings:
        return
    groups = _actual_groups(getattr(worker, "model_runner", None))
    taken: set[int] = set()
    kept_rings = []
    for ring in rings:
        if groups is not None:
            gi = _claim_group(ring, groups, taken)
            for name in ring.keep(set() if gi is None else set(ring.layers) & groups[gi]):
                logger.info(
                    "TKV recent ring: layer %s refused: it is not in the KV cache group "
                    "this ring stages (a ring stages one slot space).",
                    name,
                )
            if gi is not None:
                taken.add(gi)
        if _attach_ring(ring, worker, model):
            kept_rings.append(ring)
    TkvAttentionImpl._tkv_recent_rings = kept_rings
    if not kept_rings:
        logger.info("TKV recent ring: off (no layer holds one).")


def _attach_ring(ring: Any, worker: Any, model: Any) -> bool:
    """Attach one ring to its layers' cores and warm its stage; False when it is
    left with no layer or cannot serve the cache's kernel block."""
    modules = [(m, i) for m, i in _tkv_modules(model) if owner_of(m, i) in ring.layers]
    if not modules:
        return False
    block = _kv_block_size(modules[0][0])
    if block is not None and block != ring.page_size:
        from tkv.kernels.loaders.ring import CHUNK

        if block % CHUNK:
            logger.info(
                "TKV recent ring: off for %d layer(s) (kernel block size %d is not a "
                "multiple of %d).",
                len(ring.layers),
                block,
                CHUNK,
            )
            return False
        ring.page_size = block
    device = worker.device
    for module, impl in modules:
        impl._ensure_one_time_init(module)
        ring.attach(impl._get_core(device), owner_of(module, impl))
    vc = worker.vllm_config
    max_blk = -(-int(vc.model_config.max_model_len) // int(ring.page_size))
    ring.warm(max_seqs=int(vc.scheduler_config.max_num_seqs), block_cols=max_blk)
    logger.info("%s", ring.describe("vLLM"))
    return True


def reattach(impl: Any, core: Any) -> None:
    """Keep a core rebuilt after the boot attach on its ring."""
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

    name = getattr(impl, "_layer_name", None)
    if name is None:
        return
    owner = impl.kv_sharing_target_layer_name or name
    for ring in getattr(TkvAttentionImpl, "_tkv_recent_rings", ()):
        if ring.attached and ring.attach(core, owner):
            return


def stage_for_forward(core: Any, attn_metadata: Any) -> None:
    "Stage ring rows for the current forward pass."
    ring = getattr(core, "_recent_ring", None)
    if ring is None or core.is_kv_sharing:
        return
    ring.rows_for_step(attn_metadata, attn_metadata.slot_mapping)
