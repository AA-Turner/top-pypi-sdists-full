# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"SGLang adapter and helpers for deriving engine boot facts."

from __future__ import annotations

import dataclasses
import os
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping, Sequence
from typing import Any

from tkv.engine import (
    BootPlan,
    BudgetExceeded,
    BudgetModel,
    DeploymentShape,
    EngineCaps,
    LayerFacts,
    MemoryReport,
    OProjTarget,
    Phase,
    Requested,
    plan_memory,
    refuse_layer,
    ring_layer_shapes,
)
from tkv.errors import TkvConfigError, UnsupportedFeatureError
from tkv.integrations.sglang._args import cuda_graph_max_bs, runner_args
from tkv.integrations.sglang._recent_ring import (
    book_bytes,
    layer_bits,
    max_running,
    ring_max_tokens,
    ring_off_reason,
)
from tkv.runtime.attend.engine_prewarm import PrewarmLayer
from tkv.runtime.calibration import resolve_per_layer_tkv_bits

#: Page sizes the codec cache is validated at.
SUPPORTED_TKV_PAGE_SIZES = frozenset({1, 16, 32, 64, 128})

#: The engine's switch between uniform (``static``) and per-request verify widths.
_RAGGED_VERIFY_ENV = "SGLANG_RAGGED_VERIFY_MODE"

#: Algorithms whose verify batch is a tree for any ``--speculative-eagle-topk``.
_TREE_ALGORITHMS = frozenset({"NGRAM"})

UNSERVED_SPECULATION_REMEDY = "Use SGLANG_RAGGED_VERIFY_MODE=static with --kv-cache-dtype tkv."

CONTEXT_PARALLEL_REMEDY = "Set --dcp-size and --attn-cp-size to 1 and shard with --tp-size."

MLA_REMEDY = "Drop --page-size and TKV_PAGE_SIZE."
PAGE_SIZE_REMEDY = "Set --page-size or TKV_PAGE_SIZE to one of those."


# ── reading the runner ───────────────────────────────────────────────────────


def _text_configs(model_config: Any) -> list[Any]:
    out: list[Any] = []
    for attr in ("hf_text_config", "hf_config"):
        hf = getattr(model_config, attr, None)
        if hf is None:
            continue
        out.append(hf)
        get_text = getattr(hf, "get_text_config", None)
        if callable(get_text):
            out.append(get_text())
        out.append(getattr(hf, "text_config", None))
    return [c for c in out if c is not None]


def sliding_window_reason(runner: Any) -> str | None:
    "Why the runner uses sliding-window attention, or ``None``."
    window = getattr(runner, "sliding_window_size", None)
    if window is not None and int(window) > -1:
        return f"the model declares sliding-window attention (SGLang window size {int(window)})"
    if bool(getattr(getattr(runner, "model_config", None), "is_hybrid_swa", False)):
        return "SGLang resolved the model to its hybrid sliding-window (two-pool) KV layout"
    return None


def kv_sharing_reason(runner: Any) -> str | None:
    """Why this runner serves KV-sharing layers, or ``None``."""
    for cfg in _text_configs(getattr(runner, "model_config", None)):
        n = getattr(cfg, "num_kv_shared_layers", 0)
        if isinstance(n, int) and n > 0:
            return f"the model shares KV across layers (num_kv_shared_layers={n})"
    return None


def _algorithm_name(server_args: Any) -> str | None:
    alg = getattr(server_args, "speculative_algorithm", None)
    if alg is None:
        return None
    return str(getattr(alg, "name", alg)).upper()


def unserved_speculation_reason(server_args: Any) -> str | None:
    """Why this run asks for a speculative verify this backend does not serve, or ``None``."""
    name = _algorithm_name(server_args)
    if name is None or name == "NONE":
        return None
    ragged = os.environ.get(_RAGGED_VERIFY_ENV, "static")
    if ragged != "static":
        return f"{_RAGGED_VERIFY_ENV}={ragged}"
    return None


def context_parallel_reason(server_args: Any) -> str | None:
    """Why this run shards a sequence's KV across ranks, or ``None``."""
    for attr, flag in (("dcp_size", "--dcp-size"), ("attn_cp_size", "--attn-cp-size")):
        size = int(getattr(server_args, attr, 1) or 1)
        if size > 1:
            return f"context parallelism ({flag} {size})"
    for flag in ("enable_prefill_cp", "enable_prefill_context_parallel"):
        if getattr(server_args, flag, False):
            return f"prefill context parallelism ({flag})"
    return None


def refuse_tree_on_windowed_layers(
    swa: bool, *, tree_verify: bool, draft_tree: tuple[int, int] | None
) -> None:
    "Refuse speculative tree verification with sliding-window layers."
    if swa and (tree_verify or draft_tree is not None):
        raise UnsupportedFeatureError(
            "TKV (SGLang) serves a speculative tree only on a model without sliding-window "
            "layers: the windowed layers' block table (swa_block_table) carries no ancestor "
            "mask or per-branch rows, so the tree would be served to them as a chain. Use "
            "--speculative-eagle-topk 1 with a sliding-window model."
        )


def tree_verify_requested(server_args: Any) -> bool:
    "Whether the run requests tree verification."
    name = _algorithm_name(server_args)
    if name is None or name == "NONE":
        return False
    if name in _TREE_ALGORITHMS:
        return True
    return int(getattr(server_args, "speculative_eagle_topk", 1) or 1) > 1


def requested_of_runner(runner: Any) -> Requested:
    """What the loaded model and the run's ``ServerArgs`` ask of the codec path."""
    sa = runner_args(runner)
    unserved = unserved_speculation_reason(sa) if sa is not None else None
    context = context_parallel_reason(sa) if sa is not None else None
    return Requested(
        model=getattr(getattr(runner, "model_config", None), "model_path", "<model>"),
        page_size=getattr(runner, "page_size", None),
        sliding_window=sliding_window_reason(runner),
        kv_sharing=kv_sharing_reason(runner),
        unserved_speculation=unserved,
        context_parallel=context,
        remedy=UNSERVED_SPECULATION_REMEDY
        if unserved
        else (CONTEXT_PARALLEL_REMEDY if context else ""),
    )


def requested_of_server_args(server_args: Any, *, is_mla: bool, page_size: Any) -> Requested:
    """What ``ServerArgs`` ask, before any model is loaded."""
    unserved = unserved_speculation_reason(server_args)
    context = context_parallel_reason(server_args)
    remedy = (
        UNSERVED_SPECULATION_REMEDY if unserved else CONTEXT_PARALLEL_REMEDY if context else None
    )
    remedy = remedy or (MLA_REMEDY if is_mla else PAGE_SIZE_REMEDY)
    return Requested(
        page_size=None if page_size is None else int(page_size),
        mla=is_mla,
        unserved_speculation=unserved,
        context_parallel=context,
        remedy=remedy,
    )


def core_window(sglang_window: Any) -> int | None:
    "Convert SGLang's sliding-window size to the codec core's window."
    if sglang_window is None or int(sglang_window) < 0:
        return None
    return int(sglang_window) + 1


def layer_facts(layer: Any, *, gated: bool = False) -> LayerFacts:
    "Convert SGLang attention-layer metadata to ``LayerFacts``."
    window = getattr(layer, "sliding_window_size", -1)
    attn_type = getattr(layer, "attn_type", None)
    slopes = getattr(layer, "alibi_slopes", None)
    return LayerFacts(
        layer_id=int(layer.layer_id),
        num_q_heads=int(getattr(layer, "tp_q_head_num", 0) or 0),
        num_kv_heads=int(getattr(layer, "tp_k_head_num", 0) or 0),
        head_dim=int(getattr(layer, "head_dim", 0) or 0),
        sliding_window=core_window(window),
        output_gated=gated,
        has_alibi=slopes is not None and len(slopes) > 0,
        logits_soft_cap=float(getattr(layer, "logit_cap", 0.0) or 0.0),
        attn_type=str(getattr(attn_type, "value", attn_type))
        if attn_type is not None
        else "decoder",
    )


def _own_index(block: Any, attn: Any) -> int:
    "Return an attention block's decoder-layer index."
    own = getattr(block, "layer_id", None)
    return int(attn.layer_id) if own is None else int(own)


def owner_layer_ids(runner: Any, ids: Iterable[int]) -> list[int]:
    "Filter layer IDs to exclude KV-sharing consumers."
    ids = [int(i) for i in ids]
    model = getattr(runner, "model", None)
    if kv_sharing_reason(runner) is None or model is None:
        return ids
    named = {int(attn.layer_id) for _, _, _, attn in iter_attn_blocks(model)}
    return [i for i in ids if i in named]


def shared_attn_owners(model: Any) -> dict[int, tuple[int, int]]:
    "Map shared-attention modules to their own and KV-owner layer IDs."
    return {
        id(attn): (_own_index(block, attn), int(attn.layer_id))
        for _, block, _, attn in iter_attn_blocks(model)
        if _own_index(block, attn) != int(attn.layer_id)
    }


def iter_attn_blocks(model: Any) -> Iterator[tuple[str, Any, Any, Any]]:
    "Yield attention blocks with their names, projections, and attention modules."
    for name, m in model.named_modules():
        o_proj = getattr(m, "o_proj", None)
        attn = getattr(m, "attn", None)
        if o_proj is None or attn is None:
            continue
        if getattr(attn, "layer_id", None) is None:
            continue
        yield name, m, o_proj, attn


# ── the adapter ──────────────────────────────────────────────────────────────


class SglangAdapter:
    """:class:`~tkv.engine.EngineAdapter` over a SGLang ``ModelRunner``.

    Built without a runner for the ``CONFIG`` phase (``ServerArgs`` resolution
    knows no model), and with one from the pool factory on. ``binder`` registers a
    ``--kv-cache-dtype`` name with SGLang's plugin registry.
    """

    caps = EngineCaps(
        phases=frozenset(Phase),
        budget_model=BudgetModel.TOKENS,
        ring_layouts=frozenset({"lanes", "slot_keyed"}),
        page_sizes=SUPPORTED_TKV_PAGE_SIZES,
        mla_page_sizes=frozenset({1}),
        sliding_window=True,
        kv_sharing=True,
        tree_speculation=True,
        calibration_bootstrap=True,
    )

    def __init__(
        self,
        runner: Any = None,
        *,
        kv_layer_ids: Iterable[int] = (),
        num_q_heads: int = 0,
        num_kv_heads: int = 0,
        cell_size: int = 1,
        binder: Callable[[str, Any], None] | None = None,
    ) -> None:
        self.runner = runner
        self.kv_layer_ids = [int(i) for i in kv_layer_ids]
        self._num_q_heads = int(num_q_heads)
        self._num_kv_heads = int(num_kv_heads)
        self._cell_size = max(1, int(cell_size))
        self._binder = binder
        self._blocks: dict[int, tuple[str, Any, Any]] = {}

    def _need_runner(self) -> Any:
        if self.runner is None:
            raise TkvConfigError(
                "SglangAdapter has no runner: the shape and layers exist from the pool "
                "factory on, not while ServerArgs are being resolved"
            )
        return self.runner

    def shape(self) -> DeploymentShape:
        runner = self._need_runner()
        sa, mc = runner_args(runner), runner.model_config
        spec = getattr(sa, "speculative_algorithm", None) is not None
        drafts = int(getattr(sa, "speculative_num_draft_tokens", 0) or 0) if spec else 0
        graph_bs = cuda_graph_max_bs(sa)
        chunk = int(getattr(sa, "chunked_prefill_size", 0) or 0) or int(
            getattr(sa, "max_prefill_tokens", 0) or 0
        )
        return DeploymentShape(
            # Every attention layer served, a KV-sharing consumer included.
            num_layers=len(self.layers()) or len(self.kv_layer_ids),
            num_q_heads=self._num_q_heads,
            num_kv_heads=self._num_kv_heads,
            head_dim=int(mc.head_dim),
            page_size=int(runner.page_size),
            max_model_len=int(mc.context_len),
            max_num_seqs=max_running(runner),
            max_num_batched_tokens=max(chunk, 1),
            draft_tokens=drafts,
            max_capture_rows=graph_bs * max(drafts, 1) if graph_bs else None,
        )

    def layers(self) -> list[LayerFacts]:
        """The attention layers the TKV pool manages, in layer order: the blocks of
        ``runner.model`` whose id is in ``kv_layer_ids`` (a hybrid model's linear
        layers and a draft tower walked through the same model object are not)."""
        model = getattr(self._need_runner(), "model", None)
        if model is None:
            return []
        managed = set(self.kv_layer_ids)
        found: dict[int, tuple[str, Any, Any, Any]] = {}
        for name, block, o_proj, attn in iter_attn_blocks(model):
            if _own_index(block, attn) == int(attn.layer_id):
                found.setdefault(int(attn.layer_id), (name, block, o_proj, attn))
        out = []
        for layer_id in sorted(found.keys() & managed):
            name, block, o_proj, attn = found[layer_id]
            self._blocks[layer_id] = (name, block, o_proj)
            out.append(layer_facts(attn, gated=bool(getattr(block, "attn_output_gate", False))))
        # A consumer reads its owner's slab; it is a layer of its own for the
        # o_proj fold (its V is the owner's rotated V) and for the refusals.
        for name, block, o_proj, attn in iter_attn_blocks(model):
            own = _own_index(block, attn)
            if own != int(attn.layer_id) and int(attn.layer_id) in managed:
                self._blocks[own] = (name, block, o_proj)
                facts = layer_facts(attn, gated=bool(getattr(block, "attn_output_gate", False)))
                out.append(dataclasses.replace(facts, layer_id=own, kv_shared_from=facts.layer_id))
        return sorted(out, key=lambda facts: facts.layer_id)

    def locate_o_proj(self, layer: LayerFacts) -> OProjTarget | None:
        if layer.layer_id not in self._blocks:
            self.layers()
        found = self._blocks.get(layer.layer_id)
        if found is None:
            return None
        _, block, o_proj = found
        return OProjTarget(
            o_proj,
            num_heads=layer.num_q_heads,
            head_size=layer.head_dim or int(self._need_runner().model_config.head_dim),
            gated=bool(getattr(block, "attn_output_gate", False)),
        )

    def pay(self, nbytes: int, *, label: str) -> int:
        """Take ``nbytes`` out of the runner's token budget, in whole pages of
        tokens (:func:`~tkv.integrations.sglang._recent_ring.book_bytes`)."""
        if nbytes < 0:
            raise TkvConfigError(f"pay({nbytes}, label={label!r}): bytes must be non-negative")
        if nbytes == 0:
            return 0
        booked = book_bytes(self._need_runner(), nbytes, self._cell_size)
        if booked is None:
            raise BudgetExceeded(f"{label}: {nbytes} B would take every token slot")
        tokens, _ = booked
        return tokens * self._cell_size

    def bind_cache_dtype(self, name: str, torch_dtype: Any) -> None:
        if self._binder is None:
            raise TkvConfigError("SglangAdapter was built without a registry binder")
        self._binder(name, torch_dtype)


def model_soft_cap(runner: Any) -> float:
    "Return the model's attention logit soft-cap, or zero if absent."
    return float(getattr(runner.model_config.hf_text_config, "attn_logit_softcapping", 0.0) or 0.0)


#: The MLA route whose decode no kernel gives a soft-cap or ALiBi: the codec's fused
#: latent decode. The bf16 bypass runs SGLang's own MLA kernels, which apply the cap.
MLA_CODEC_ROUTE = "the MLA codec decode"


def refuse_unscored_mla_model(runner: Any) -> None:
    "Refuse MLA models whose attention config uses a soft-cap."
    cap = model_soft_cap(runner)
    if cap:
        refuse_layer(
            BootPlan(SglangAdapter(), engine="SGLang"),
            LayerFacts(
                layer_id=0,
                num_q_heads=0,
                num_kv_heads=0,
                head_dim=0,
                logits_soft_cap=cap,
                unscored_route=MLA_CODEC_ROUTE,
            ),
            where=f"the MLA model {getattr(runner.model_config, 'model_path', '<model>')}",
        )


def refuse_unscored_mla_layer(layer: Any) -> None:
    "Refuse an MLA attention layer with a soft-cap or ALiBi."
    refuse_layer(
        BootPlan(SglangAdapter(), engine="SGLang"),
        dataclasses.replace(layer_facts(layer), unscored_route=MLA_CODEC_ROUTE),
        where=f"MLA layer {layer.layer_id}",
    )


def prewarm_layers(pool: Any, runner: Any) -> list[PrewarmLayer]:
    "Return prewarm metadata for every layer served by the pool."
    if hasattr(pool, "full_kv_pool"):
        return prewarm_layers(pool.full_kv_pool, runner) + prewarm_layers(pool.swa_kv_pool, runner)
    softcap = model_soft_cap(runner)
    ring = getattr(pool, "recent_ring", None)
    return [
        PrewarmLayer.from_ops(
            pool._ops_per_layer[i],
            head_dim=pool.head_dim,
            num_q_heads=pool.q_head_num,
            num_kv_heads=pool.head_num,
            k_bits=pool._layer_bits[i][0],
            v_bits=pool._layer_bits[i][1],
            sliding_window=pool.sliding_window,
            ring=None if ring is None else ring.layers.get(int(lid)),
            softcap=softcap,
        )
        for i, lid in enumerate(pool._kv_layer_ids)
    ]


def ring_layers(
    runner: Any,
    kv_layer_ids: list[int],
    num_q_heads: int,
    num_kv_heads: int,
    head_dim: int | None = None,
) -> dict:
    "Return ring layer shapes keyed by layer ID."
    bits = resolve_per_layer_tkv_bits(len(kv_layer_ids), layer_ids=kv_layer_ids)
    head_dim = int(head_dim or runner.model_config.head_dim)
    return ring_layer_shapes(
        (
            i,
            LayerFacts(
                layer_id=i, num_q_heads=num_q_heads, num_kv_heads=num_kv_heads, head_dim=head_dim
            ),
            b,
        )
        for i, b in zip(kv_layer_ids, bits, strict=True)
    )


def plan_codec_memory(
    plan: BootPlan,
    runner: Any,
    kv_layer_ids: list[int],
    *,
    num_q_heads: int,
    num_kv_heads: int,
    cell_size: int,
    kv_budget_bytes: int | None = None,
    head_dim: int | None = None,
    extra_ring_layers: Sequence[Mapping[Hashable, tuple[int, int]]] = (),
    bf16_slab: bool = False,
) -> MemoryReport:
    "Plan codec memory allocations against the runner's token budget."
    return plan_memory(
        plan,
        ring_layers={}
        if bf16_slab
        else ring_layers(runner, kv_layer_ids, num_q_heads, num_kv_heads, head_dim),
        extra_ring_layers=() if bf16_slab else extra_ring_layers,
        ring_max_tokens=ring_max_tokens(runner),
        ring_off=ring_off_reason(runner),
        kv_budget_bytes=(
            int(runner.max_total_num_tokens) * max(1, cell_size)
            if kv_budget_bytes is None
            else kv_budget_bytes
        ),
        int8_bits=layer_bits(runner),
        bf16_slab=bf16_slab,
    )
