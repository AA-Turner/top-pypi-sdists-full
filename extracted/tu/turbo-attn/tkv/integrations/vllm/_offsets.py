# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Utilities for composite cache regions and per-layer offsets."

from __future__ import annotations

from tkv.integrations.vllm._vllm_compat import engine_places_kv_views, get_logger

logger = get_logger(__name__)

__all__ = [
    "_SENTINEL",
    "composite_region_view",
    "layer_region",
    "rebind_composite_layers",
    "get_layer_offsets",
    "publish_layer_offsets",
    "get_layer_offset",
    "publish_offsets_from_config",
    "_resolve_composite_offset_from_runner",
    "_reset_layer_offsets",
]

# Layout: ``layer_name -> (start, end, k_bw, v_bw)``. Each layer's
# TkvAttentionImpl reads its tuple once on the first forward call and
# caches :func:`composite_region_view` of the shared composite kv_cache
# tensor (strided view, CUDAGraph-safe — no allocation, same storage).
#
# Excluded from the spec hash/eq so the offsets dict can be mutated by
# merge() without invalidating the spec's identity bucket.
_TKV_LAYER_OFFSETS: dict[str, tuple[int, int, int, int]] | None = None


# Sentinel used by :class:`TkvAttentionImpl.forward` to distinguish
# "attribute not yet set" (first forward — must resolve) from "attribute
# set to None" (resolved on first forward; this layer is NOT in a
# composite group — uniform-bits path, no slice needed). Replaces the
# per-step ``hasattr(self, "_composite_view")`` lookup with a single
# attribute fetch + identity compare.
_SENTINEL = object()


def _whole_composite(kv_cache):
    "Recover the complete composite tensor behind a cache view."
    if kv_cache.dim() != 3 or kv_cache.element_size() != 1:
        return kv_cache
    # An engine that places every layer's view (vLLM >= 0.31) never narrows a
    # composite; its views also do not start at the storage's first byte.
    if engine_places_kv_views():
        return kv_cache
    pages, page_size, width = (int(x) for x in kv_cache.shape)
    s0, s1, s2 = (int(x) for x in kv_cache.stride())
    whole = s0 // page_size if page_size > 0 else 0
    if (
        s2 != 1
        or s1 != width
        or s0 != page_size * whole
        or whole <= width
        or int(kv_cache.storage_offset()) != 0
        or kv_cache.untyped_storage().nbytes() < pages * s0
    ):
        return kv_cache
    return kv_cache.as_strided((pages, page_size, whole), (s0, whole, 1), 0)


def composite_region_view(kv_cache, start: int, end: int):
    "Return a layer's cache region from a composite tensor."
    start, end = int(start), int(end)
    kv_cache = _whole_composite(kv_cache)
    pages, page_size, width = (int(x) for x in kv_cache.shape)
    if kv_cache.element_size() != 1 or not kv_cache.is_contiguous():
        raise ValueError("a composite cache is a contiguous uint8 (pages, page_size, slot) tensor")
    if not 0 <= start < end <= width:
        raise ValueError(f"layer region [{start}:{end}] outside the {width} B composite slot")
    from tkv.runtime.kv_pool import page_block_view

    rows = kv_cache.view(pages, page_size * width)
    return page_block_view(rows, (pages, page_size, end - start), page_size * start)


def layer_region(kv_cache, start: int, end: int):
    "Return a layer's cache region from a composite or region tensor."
    if int(kv_cache.shape[-1]) == int(end) - int(start):
        if start == 0 or kv_cache.storage_offset() or engine_places_kv_views():
            return kv_cache
        # Older runners sometimes bind a zero-offset prefix of the composite.
        # An independently allocated layer already has its own dense stride.
        if kv_cache.stride(0) == kv_cache.shape[1] * kv_cache.shape[2]:
            return kv_cache
    return composite_region_view(kv_cache, start, end)


def squeeze_packed_head_dim(runner) -> int:
    "Remove singleton head dimensions from TKV cache views; return the number changed."
    if runner is None:
        return 0
    cfg = getattr(runner, "compilation_config", None)
    if cfg is None:
        cfg = getattr(getattr(runner, "vllm_config", None), "compilation_config", None)
    ctx = getattr(cfg, "static_forward_context", None) or {}
    n = 0
    for module in ctx.values():
        impl = getattr(module, "impl", None)
        if not type(impl).__module__.startswith("tkv."):
            continue
        kv = getattr(module, "kv_cache", None)
        tensors = list(kv) if isinstance(kv, (list, tuple)) else [kv]
        out = []
        for t in tensors:
            if hasattr(t, "dim") and t.dim() == 4 and int(t.shape[1]) == 1:
                t = t.squeeze(1)
                n += 1
            out.append(t)
        if isinstance(kv, list):
            module.kv_cache = out
        elif isinstance(kv, tuple):
            module.kv_cache = tuple(out)
        elif kv is not None:
            module.kv_cache = out[0]
    return n


def rebind_composite_layers(runner) -> int:
    "Bind each composite layer's cache to its own region."
    if runner is None or not _TKV_LAYER_OFFSETS:
        return 0
    cfg = getattr(runner, "compilation_config", None)
    if cfg is None:
        cfg = getattr(getattr(runner, "vllm_config", None), "compilation_config", None)
    ctx = getattr(cfg, "static_forward_context", None) or {}
    n = 0
    composite_ptrs: set[int] = set()
    regions: list = []
    for name, off in _TKV_LAYER_OFFSETS.items():
        module = ctx.get(name)
        kv = getattr(module, "kv_cache", None)
        if kv is None:
            continue
        start, end = int(off[0]), int(off[1])

        tensors = list(kv) if isinstance(kv, (list, tuple)) else [kv]
        rebound = []
        for t in tensors:
            if hasattr(t, "dim") and t.dim() == 3 and t.numel() > 0:
                r = layer_region(t, start, end)
                if r is not t:
                    n += 1
                    composite_ptrs.add(t.data_ptr())
                    regions.append(r)
                t = r
            rebound.append(t)
        if isinstance(kv, list):
            module.kv_cache = rebound
        elif isinstance(kv, tuple):
            module.kv_cache = tuple(rebound)
        else:
            module.kv_cache = rebound[0]
    _rebind_runner_cache_list(runner, composite_ptrs, regions)
    return n


def _rebind_runner_cache_list(runner, composite_ptrs: set[int], regions: list) -> None:
    "Replace composite cache entries with their layer regions in the runner's cache list."
    caches = getattr(runner, "kv_caches", None)
    if not composite_ptrs or not isinstance(caches, list):
        return
    kept = [c for c in caches if c is None or c.data_ptr() not in composite_ptrs]
    caches[:] = kept + regions


def get_layer_offsets() -> dict[str, tuple[int, int, int, int]] | None:
    """Return the current module-global per-layer offset map (or None)."""
    return _TKV_LAYER_OFFSETS


def get_layer_offset(layer_name: str) -> tuple[int, int, int, int] | None:
    """Return one layer's (start, end, k_bw, v_bw) tuple, or None."""
    if _TKV_LAYER_OFFSETS is None:
        return None
    return _TKV_LAYER_OFFSETS.get(layer_name)


def publish_layer_offsets(
    offsets: dict[str, tuple[int, int, int, int]],
    *,
    conflict_is_error: bool = False,
) -> None:
    "Merge per-layer offsets into the module-global lookup table."
    global _TKV_LAYER_OFFSETS
    if _TKV_LAYER_OFFSETS is None:
        _TKV_LAYER_OFFSETS = {}
    for name, tup in offsets.items():
        if conflict_is_error:
            existing = _TKV_LAYER_OFFSETS.get(name)
            if existing is not None and existing != tup:
                raise RuntimeError(
                    f"TKV composite merge: layer {name!r} already has "
                    f"offsets {existing}, refusing to overwrite with {tup}."
                )
        _TKV_LAYER_OFFSETS[name] = tup


def publish_offsets_from_config(kv_cache_config) -> int:
    "Publish composite per-layer offsets from a worker's cache configuration; return the number published."
    n = 0
    for group in getattr(kv_cache_config, "kv_cache_groups", None) or ():
        offsets = getattr(group.kv_cache_spec, "per_layer_offsets", None)
        if offsets:
            publish_layer_offsets(offsets)
            n += len(offsets)
    return n


def _reset_layer_offsets() -> None:
    """Clear the module-global offset map (test helper)."""
    global _TKV_LAYER_OFFSETS
    _TKV_LAYER_OFFSETS = None


def _resolve_composite_offset_from_runner(
    layer_name: str,
) -> tuple[int, int, int, int] | None:
    "Resolve a composite layer's offset from worker configuration."
    try:
        from vllm.config import get_current_vllm_config_or_none

        vc = get_current_vllm_config_or_none()
    except Exception:
        return None
    if vc is None:
        return None
    # The runner stashes its KVCacheConfig on the runner object, but
    # the runner isn't trivially reachable from the AttentionImpl (no
    # back-reference is set up at construction time). Walk through the
    # forward-context registry instead — vllm registers each Attention
    # module's owning runner there during init. Falls through to None
    # when the runner is built but the config hasn't been attached yet
    # (rare; we only land here on first forward).
    runner = None
    try:
        # Best-effort runner discovery via ContextHolder. Different
        # vllm versions stash this differently; tolerate any failure.
        from vllm.forward_context import get_forward_context

        fc = get_forward_context()
        runner = getattr(fc, "kv_cache_config", None)
    except Exception:
        runner = None
    if runner is None:
        # Fallback: walk static_forward_context for a layer whose
        # config we can find via its attached KVCacheGroupSpec.
        try:
            cc = vc.compilation_config
            if cc is not None:
                ctx = cc.static_forward_context or {}
                # ``ctx[layer_name]`` is the Attention module. Check
                # if vllm attached a kv_cache_config or kv_cache_group
                # reference. (No public API for this — best effort.)
                attn_layer = ctx.get(layer_name)
                if attn_layer is not None:
                    grp = getattr(attn_layer, "_kv_cache_group_spec", None)
                    if (
                        grp is not None
                        and getattr(grp.kv_cache_spec, "per_layer_offsets", None) is not None
                    ):
                        offsets = grp.kv_cache_spec.per_layer_offsets
                        publish_layer_offsets(offsets)
                        return offsets.get(layer_name)
        except Exception:
            pass
        return None
    # Runner-attached config path.
    try:
        for group in runner.kv_cache_groups:
            offsets = getattr(group.kv_cache_spec, "per_layer_offsets", None)
            if offsets is not None and layer_name in offsets:
                publish_layer_offsets(offsets)
                return offsets[layer_name]
    except Exception:
        return None
    return None
