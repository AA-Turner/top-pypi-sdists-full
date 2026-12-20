# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"TKV KV-cache spec subclasses for the vLLM backend."

from __future__ import annotations

from dataclasses import dataclass, field

import torch

from tkv.integrations.vllm._layout_bytes import (
    engine_page_size,
    normalised_head_waste,
    page_layout,
    slot_bytes,
)
from tkv.integrations.vllm._offsets import publish_layer_offsets
from tkv.integrations.vllm._vllm_compat import (
    FullAttentionSpec,
    SlidingWindowSpec,
    get_logger,
)
from tkv.integrations.vllm.bit_allocation import (
    _get_tq_bit_width,
    _get_tq_k_bit_width,
    _get_tq_v_bit_width,
    _resolve_draft_layer_alias,
    _resolve_per_layer_bits,
)

logger = get_logger(__name__)


# tkv-bypass bypass (--kv-cache-dtype=tkv-bypass) carries NO codec bits, so the
# spec's bit-width default factories must not hard-raise "TKV_BITS unset" during
# construction (e.g. the hybrid-block-size probe builds a spec with no bits).
# Return None instead; ``slot_size_bytes`` sizes bf16 from the raw slot and
# re-asserts the TKV_BITS guard for the codec (uint8) path.
def _tq_bit_width_optional() -> int | None:
    try:
        return _get_tq_bit_width()
    except RuntimeError:
        return None


def _tq_k_bit_width_optional() -> int | None:
    try:
        return _get_tq_k_bit_width()
    except RuntimeError:
        return None


def _tq_v_bit_width_optional() -> int | None:
    try:
        return _get_tq_v_bit_width()
    except RuntimeError:
        return None


def _is_bypass_spec(spec) -> bool:
    "Return whether the spec sizes a native bypass slot."
    from tkv.runtime.bypass_bf16 import bypass_mode_active

    return bypass_mode_active() or spec.dtype == torch.bfloat16


def _bypass_slot_bytes(spec) -> int:
    """Bytes one token occupies in a tkv-bypass slab: the engine-declared
    native slot."""
    from tkv.runtime.bypass_slot import bypass_kv_slot

    return bypass_kv_slot().slot_bytes(spec.num_kv_heads, spec.head_size)


def _bypass_page_size_bytes(spec) -> int:
    """Per-page bytes for a tkv-bypass slab: the engine-declared native slot
    times the block size."""
    return spec.block_size * _bypass_slot_bytes(spec)


class PackedPageSpecMixin:
    "Expose packed TKV page geometry through vLLM's spec properties."

    @property
    def slot_size_bytes(self) -> int:
        """Bytes one token occupies in this spec's page."""
        raise NotImplementedError

    @property
    def num_heads(self) -> int:
        return 1

    @property
    def state_content_size_bytes(self) -> int:
        return self.slot_size_bytes

    @property
    def unpadded_page_size_bytes(self) -> int:
        return self.block_size * self.slot_size_bytes

    @property
    def real_page_size_bytes(self) -> int:
        return self.unpadded_page_size_bytes


__all__ = [
    "PackedPageSpecMixin",
    "TkvFullAttentionSpec",
    "TkvSlidingWindowSpec",
    "adopt_layer_identity",
    "to_tkv_spec",
]


def adopt_layer_identity(spec, layer_name: str | None):
    "Return a spec carrying the layer identity and its resolved bit widths."
    import dataclasses

    from tkv.config import tkv_flags
    from tkv.integrations.vllm.bit_allocation import per_layer_allocation_active

    if (
        spec is None
        or layer_name is None
        or not isinstance(spec, (TkvFullAttentionSpec, TkvSlidingWindowSpec))
        or spec.layer_name is not None
        or _is_bypass_spec(spec)  # tkv-bypass carries no codec bits
        or not tkv_flags().per_layer_slots
        or not per_layer_allocation_active()
    ):
        return spec
    per = _resolve_per_layer_bits(layer_name)
    if per is None:
        return dataclasses.replace(spec, layer_name=layer_name)
    return dataclasses.replace(
        spec,
        layer_name=layer_name,
        tq_k_bit_width=per[0],
        tq_v_bit_width=per[1],
        tq_bit_width=max(per),
    )


@dataclass(frozen=True, kw_only=True)
class TkvSlidingWindowSpec(PackedPageSpecMixin, SlidingWindowSpec):
    "Sliding-window attention KV-cache spec with TKV compressed storage."

    # Optional vLLM layer name (e.g. ``model.layers.7.self_attn.attn``).
    # Excluded from equality/hashing so two layers with the same resolved
    # (k,v) bits compare equal — required by vLLM's
    # `_get_kv_cache_groups_uniform_page_size` which buckets layers by
    # spec identity (otherwise every layer would be its own group and
    # the per-pattern padding would explode the KV budget). Per-layer bit
    # adoption from this name happens in :meth:`for_layer`, NOT here.
    layer_name: str | None = field(default=None, compare=False, hash=False)

    tq_bit_width: int | None = field(default_factory=_tq_bit_width_optional)
    tq_k_bit_width: int | None = field(default_factory=_tq_k_bit_width_optional)
    tq_v_bit_width: int | None = field(default_factory=_tq_v_bit_width_optional)
    head_size_v: int | None = None  # optional, for symmetric spec API

    @classmethod
    def for_layer(cls, *, layer_name: str | None = None, **kwargs) -> TkvSlidingWindowSpec:
        "Construct a spec with the layer's resolved smart-quant bit widths."
        per_layer = _resolve_per_layer_bits(layer_name)
        if per_layer is not None and not ("tq_k_bit_width" in kwargs or "tq_v_bit_width" in kwargs):
            kwargs["tq_k_bit_width"] = per_layer[0]
            kwargs["tq_v_bit_width"] = per_layer[1]
            kwargs["tq_bit_width"] = max(per_layer)
        return cls(layer_name=layer_name, **kwargs)

    @classmethod
    def get_manager_class(cls):
        # Protocol method consulted by vllm.v1.core.single_type_kv_cache_manager
        # in lieu of plugin-time spec_manager_map mutation.
        from vllm.v1.core.single_type_kv_cache_manager import SlidingWindowManager

        return SlidingWindowManager

    @property
    def slot_size_bytes(self) -> int:
        # Override parent's bf16 calculation with the TQ-compressed slot.
        # PackedPageSpecMixin turns this into every page-size property vLLM
        # reads, and the base AttentionSpec.page_size_bytes wraps those with
        # page_size_padded handling so vLLM's hybrid-page-size unifier works
        # automatically.
        if _is_bypass_spec(self):
            return _bypass_slot_bytes(self)  # tkv-bypass: the model's native slot
        k_bw = self.tq_k_bit_width if self.tq_k_bit_width is not None else self.tq_bit_width
        v_bw = self.tq_v_bit_width if self.tq_v_bit_width is not None else self.tq_bit_width
        if k_bw is None or v_bw is None:
            _get_tq_bit_width()  # re-raise the TKV_BITS-unset guard (codec path)
        # A layer's own page: tkv.runtime.layout.page_layout at the page
        # size every real page has (engine_page_size).
        return slot_bytes(
            self.num_kv_heads,
            self.head_size,
            k_bw,
            v_bw,
            page_size=engine_page_size(self.block_size),
        )


@dataclass(frozen=True, kw_only=True)
class TkvFullAttentionSpec(PackedPageSpecMixin, FullAttentionSpec):
    """Full-attention KV cache spec with TKV compressed storage.

    Inherits :class:`FullAttentionSpec` so vLLM's spec→manager
    dispatch resolves the manager via ``get_manager_class``. Overrides
    :attr:`real_page_size_bytes` to return the
    TQ-compressed slot size so the cache allocator gives us tensors of
    the right shape.
    """

    # Optional vLLM layer name. Excluded from equality/hashing so two
    # layers with the same resolved (k,v) bits compare equal (see the
    # bucketing note on TkvSlidingWindowSpec). Per-layer bit adoption
    # from this name happens in :meth:`for_layer`, NOT in __post_init__.
    layer_name: str | None = field(default=None, compare=False, hash=False)

    # All three per-layer bit-width fields are hash/eq-invisible so that
    # heterogeneous-bits allocations bucket into a single KV cache group
    # inside vllm's ``_get_kv_cache_groups_uniform_page_size`` (which
    # uses ``defaultdict[KVCacheSpec, list[str]]`` — same hash + same eq
    # → same bucket). One composite KVCacheTensor holds all attn layers;
    # per-layer differentiation lives in :attr:`per_layer_offsets`.
    #
    # ``tq_bit_width`` is set to ``max(k_bw, v_bw)`` per layer, so it ALSO
    # varies across heterogeneous-bits layers and must be excluded from
    # hash/eq alongside the K/V fields.
    tq_bit_width: int | None = field(
        default_factory=_tq_bit_width_optional, compare=False, hash=False
    )
    tq_k_bit_width: int | None = field(
        default_factory=_tq_k_bit_width_optional, compare=False, hash=False
    )
    tq_v_bit_width: int | None = field(
        default_factory=_tq_v_bit_width_optional, compare=False, hash=False
    )

    # Set on the merged ("composite") spec produced by :meth:`merge`.
    # Maps each layer in the group to ``(start_byte, end_byte, k_bw, v_bw)``
    # within the composite per-slot byte layout. ``None`` on un-merged
    # per-layer specs (the upstream-facing geometry) and on uniform-bits
    # paths where merge() returns immediately with no offset map needed.
    #
    # Excluded from hash/eq/repr so the composite spec's identity is
    # determined by its block_size / num_kv_heads / head_size / dtype
    # fields only — keeps the spec idempotent under repeated merges
    # (Dynamo can call merge() during graph capture).
    per_layer_offsets: dict[str, tuple[int, int, int, int]] | None = field(
        default=None, compare=False, hash=False, repr=False
    )

    # Number of full-attn layers fused into a composite spec; passed as a
    # constructor arg by :meth:`_build_composite_spec` (a real field, NOT
    # a post-construction object.__setattr__). 0 on un-merged specs.
    # Excluded from hash/eq/repr so it never affects spec identity.
    _composite_layer_count: int = field(default=0, compare=False, hash=False, repr=False)

    @classmethod
    def for_layer(cls, *, layer_name: str | None = None, **kwargs) -> TkvFullAttentionSpec:
        "Construct a spec with the layer's resolved smart-quant bit widths."
        per_layer = _resolve_per_layer_bits(layer_name)
        if per_layer is not None and not ("tq_k_bit_width" in kwargs or "tq_v_bit_width" in kwargs):
            kwargs["tq_k_bit_width"] = per_layer[0]
            kwargs["tq_v_bit_width"] = per_layer[1]
            kwargs["tq_bit_width"] = max(per_layer)
        return cls(layer_name=layer_name, **kwargs)

    @classmethod
    def get_manager_class(cls):
        # Protocol method consulted by vllm.v1.core.single_type_kv_cache_manager
        # in lieu of plugin-time spec_manager_map mutation.
        from vllm.v1.core.single_type_kv_cache_manager import FullAttentionManager

        return FullAttentionManager

    @classmethod
    def merge(cls, specs):
        "Merge full-attention cache specs into a composite spec."
        # Idempotent re-merge: if specs are already composite, return one.
        already_composite = [s for s in specs if s.per_layer_offsets is not None]
        if already_composite and len(already_composite) == len(specs):
            return already_composite[0]

        # Heterogeneous head_size models (e.g. Gemma 4) take the
        # head-size normalisation path. Same merge semantics, no offset
        # map (single uniform slot size, no per-layer slicing needed).
        head_sizes = {s.head_size for s in specs}
        if len(head_sizes) > 1:
            return cls._merge_heterogeneous_head_size(specs)

        page_sizes = {s.real_page_size_bytes for s in specs}
        if len(page_sizes) == 1:
            # Uniform bits across all layers — no composite needed.
            # Return a plain merged spec; KV cache config emits one
            # shared tensor per group.
            merged = super().merge(specs)
            return TkvFullAttentionSpec(
                block_size=merged.block_size,
                num_kv_heads=merged.num_kv_heads,
                head_size=merged.head_size,
                head_size_v=merged.head_size_v,
                dtype=merged.dtype,
                page_size_padded=merged.page_size_padded,
                sliding_window=merged.sliding_window,
                attention_chunk_size=merged.attention_chunk_size,
                tq_bit_width=specs[0].tq_bit_width,
                tq_k_bit_width=specs[0].tq_k_bit_width,
                tq_v_bit_width=specs[0].tq_v_bit_width,
            )

        # Composite path: heterogeneous K/V bit widths. Build per-layer
        # offsets in deterministic layer-index order so the layout is
        # stable across worker / rank boundaries.
        return cls._build_composite_spec(specs)

    @classmethod
    def _build_composite_spec(cls, specs):
        "Build a composite spec from heterogeneous-bit full-attention specs."
        from vllm.model_executor.models.utils import extract_layer_index

        def _sort_key(s):
            name = s.layer_name or ""
            try:
                idx = extract_layer_index(name)
            except Exception:
                idx = -1
            # Honour MTP / Eagle draft-head aliasing for sort order only.
            alias = _resolve_draft_layer_alias(name)
            if alias is not None:
                idx = alias
            return (idx, name)

        ordered = sorted(specs, key=_sort_key)
        # All layers in a group must share block_size / num_kv_heads /
        # head_size (we already proved head_size is uniform above; the
        # parent merge() validates the rest).
        block_size = ordered[0].block_size
        num_kv_heads = ordered[0].num_kv_heads
        head_size = ordered[0].head_size
        head_size_v = ordered[0].head_size_v

        # Offset map from tkv.runtime.layout.page_layout: ``start``/``end``
        # are each layer's per-token byte prefix, ``end - start`` its stride
        # (page-tail slots where the block size allows). The shared tensor
        # holds every layer's block back to back within each physical page
        # (_offsets.composite_region_view); the composite stride is the last
        # end.
        bits = []
        for s in ordered:
            if s.layer_name is None:
                raise RuntimeError(
                    "TkvFullAttentionSpec.merge: composite layout requires "
                    "every input spec to carry a layer_name. Got a spec with "
                    "layer_name=None — the plugin must inject layer_name "
                    "from Attention.get_kv_cache_spec."
                )
            k_bw = s.tq_k_bit_width if s.tq_k_bit_width is not None else s.tq_bit_width
            v_bw = s.tq_v_bit_width if s.tq_v_bit_width is not None else s.tq_bit_width
            bits.append((int(k_bw), int(v_bw)))
        layout = page_layout(num_kv_heads, head_size, bits, engine_page_size(block_size))
        offsets: dict[str, tuple[int, int, int, int]] = {
            s.layer_name: (slot.token_off, slot.token_off + slot.stride, slot.k_bits, slot.v_bits)
            for s, slot in zip(ordered, layout.layers, strict=True)
        }
        composite_slot_bytes = layout.stride
        composite_page_bytes = block_size * composite_slot_bytes

        # Publish to module-global lookup table for TkvAttentionImpl.
        # Merge (not replace) so partial overlaps across PP ranks / SW
        # groups compose; conflicting entries indicate a bug.
        publish_layer_offsets(offsets, conflict_is_error=True)

        # Inherit other geometry from upstream merge, but pass the
        # COMPOSITE page bytes as ``page_size_padded`` directly (a
        # constructor arg, NOT a post-construction object.__setattr__).
        # The parent merge() would otherwise inherit page_size_padded
        # from a single-layer spec (the per-layer cost), not the
        # composite sum. ``_composite_layer_count`` is likewise a real
        # field passed here — it drives the ``aggregated_layer_count``
        # property that tells EVERY vLLM accounting path this group's N
        # layers share ONE tensor whose page already sums the N per-layer
        # slots (so it multiplies the shared page by 1 instead of N).
        merged = super().merge(ordered)
        composite = TkvFullAttentionSpec(
            block_size=block_size,
            num_kv_heads=num_kv_heads,
            head_size=head_size,
            head_size_v=head_size_v,
            dtype=merged.dtype,
            page_size_padded=composite_page_bytes,
            sliding_window=merged.sliding_window,
            attention_chunk_size=merged.attention_chunk_size,
            tq_bit_width=ordered[0].tq_bit_width,
            tq_k_bit_width=ordered[0].tq_k_bit_width,
            tq_v_bit_width=ordered[0].tq_v_bit_width,
            per_layer_offsets=offsets,
            _composite_layer_count=len(ordered),
        )
        # WARNING level (not INFO) so this message lands in vllm-serve
        # logs — vllm's default logger config filters INFO from
        # third-party modules but lets WARNING+ through. This is the
        # primary boot-log evidence that the composite merge ran
        # ("1 attention group" check).
        logger.warning(
            "TKV composite-spec: merged %d full-attn layers into one group "
            "(composite slot_bytes=%d, composite page_bytes=%d). Per-layer "
            "byte ranges published to the offset lookup.",
            len(ordered),
            composite_slot_bytes,
            composite_page_bytes,
        )
        # Engines that don't consume ``aggregated_layer_count`` charge each
        # layer the FULL composite page when budgeting blocks (capacity /
        # layer_count of the ideal). Numerics are unaffected — every layer
        # reads only its own slice — but token capacity is, so surface it
        # loudly with the operator's escape hatch.
        logger.warning(
            "TKV composite-spec: if this engine's KV budget does not consume "
            "aggregated_layer_count, reported token capacity is ~1/%d of the "
            "per-layer ideal. TKV_PER_LAYER_SLOTS=0 falls back to max-width "
            "slots (more tokens, no equal-byte guarantee for mixed rungs).",
            len(ordered),
        )
        return composite

    @staticmethod
    def _warn_normalisation_waste(specs) -> None:
        "Report estimated allocation overhead from head-size normalization."
        try:
            bits = [
                (
                    s.tq_k_bit_width if s.tq_k_bit_width is not None else s.tq_bit_width,
                    s.tq_v_bit_width if s.tq_v_bit_width is not None else s.tq_bit_width,
                )
                for s in specs
            ]
            if (
                any(s.page_size_padded is not None for s in specs)
                or _is_bypass_spec(specs[0])
                or not all(k and v for k, v in bits)
            ):
                return
            extra, own = normalised_head_waste(
                [
                    (s.num_kv_heads, s.head_size, k, v)
                    for s, (k, v) in zip(specs, bits, strict=True)
                ],
                engine_page_size(specs[0].block_size),
            )
        except Exception as e:  # noqa: BLE001 - a report must never break a merge
            logger.debug("TKV heterogeneous head sizes: waste not priced (%s)", e)
            return
        if extra:
            logger.warning(
                "TKV heterogeneous head sizes: every layer is allocated at the largest head "
                "count and head dim in the group, %d extra bytes per token over the layers' "
                "own %d (%.0f%% more KV bytes for this group).",
                extra,
                sum(own),
                100.0 * extra / max(1, sum(own)),
            )

    @classmethod
    def _merge_heterogeneous_head_size(cls, specs):
        "Merge specs with heterogeneous head sizes by normalizing to the maximum geometry."
        page_sizes = {s.real_page_size_bytes for s in specs}
        # All-equal page sizes (different geometry, same bits): keep
        # the original head-size normalisation.
        if len(page_sizes) > 1:
            # Unequal page sizes with different head_sizes is unusual;
            # raise so vLLM falls back to UniformTypeKVCacheSpecs.
            raise AssertionError(
                f"TkvFullAttentionSpec: heterogeneous head_size + per-layer "
                f"bit allocation produces different page sizes "
                f"{sorted(page_sizes)}. vLLM will use UniformTypeKVCacheSpecs."
            )
        cls._warn_normalisation_waste(specs)
        max_head_size = max(s.head_size for s in specs)
        max_head_size_v = max(
            (s.head_size_v if s.head_size_v is not None else s.head_size) for s in specs
        )
        max_num_kv_heads = max(s.num_kv_heads for s in specs)
        from dataclasses import replace

        normalised = [
            replace(
                s,
                head_size=max_head_size,
                head_size_v=max_head_size_v,
                num_kv_heads=max_num_kv_heads,
            )
            for s in specs
        ]
        merged = super().merge(normalised)
        return TkvFullAttentionSpec(
            block_size=merged.block_size,
            num_kv_heads=max_num_kv_heads,
            head_size=max_head_size,
            head_size_v=max_head_size_v,
            dtype=merged.dtype,
            page_size_padded=merged.page_size_padded,
            sliding_window=merged.sliding_window,
            attention_chunk_size=merged.attention_chunk_size,
            tq_bit_width=specs[0].tq_bit_width,
            tq_k_bit_width=specs[0].tq_k_bit_width,
            tq_v_bit_width=specs[0].tq_v_bit_width,
        )

    @property
    def slot_size_bytes(self) -> int:
        # Composite spec: page bytes already encoded in page_size_padded
        # (set by _build_composite_spec). Fall through to the regular
        # per-layer calc only for the un-merged (upstream-facing) form.
        if _is_bypass_spec(self):
            return _bypass_slot_bytes(self)  # tkv-bypass: the model's native slot
        if self.per_layer_offsets is not None:
            # Recompute from offsets to keep this as the single source of
            # truth; the composite slot is the sum of per-layer slot bytes.
            return max(end for (_, end, _, _) in self.per_layer_offsets.values())
        k_bw = self.tq_k_bit_width if self.tq_k_bit_width is not None else self.tq_bit_width
        v_bw = self.tq_v_bit_width if self.tq_v_bit_width is not None else self.tq_bit_width
        if k_bw is None or v_bw is None:
            _get_tq_bit_width()  # re-raise the TKV_BITS-unset guard (codec path)
        # A layer's own page: tkv.runtime.layout.page_layout at the page
        # size every real page has (engine_page_size).
        return slot_bytes(
            self.num_kv_heads,
            self.head_size,
            k_bw,
            v_bw,
            page_size=engine_page_size(self.block_size),
        )

    @property
    def aggregated_layer_count(self) -> int:
        "Return the number of layers represented by this composite spec."
        n = self._composite_layer_count
        return n if (self.per_layer_offsets is not None and n > 1) else 1


def to_tkv_spec(spec):
    "Convert supported stock attention specs to TKV specs; leave other specs unchanged."
    import dataclasses

    if isinstance(spec, (TkvFullAttentionSpec, TkvSlidingWindowSpec)):
        return spec
    if FullAttentionSpec is SlidingWindowSpec:
        if type(spec) is FullAttentionSpec:
            target = TkvFullAttentionSpec
        else:
            return spec
    elif type(spec) is SlidingWindowSpec:
        target = TkvSlidingWindowSpec
    elif type(spec) is FullAttentionSpec:
        target = TkvFullAttentionSpec
    else:
        return spec
    names = {f.name for f in dataclasses.fields(target) if f.init}
    return target(
        **{
            f.name: getattr(spec, f.name)
            for f in dataclasses.fields(spec)
            if f.init and f.name in names
        }
    )
