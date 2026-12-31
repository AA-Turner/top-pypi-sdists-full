# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Protocol and data types for serving-engine adapters."

from __future__ import annotations

import enum
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

__all__ = [
    "BudgetModel",
    "DeploymentShape",
    "EngineAdapter",
    "EngineCaps",
    "LayerFacts",
    "OProjTarget",
    "Phase",
]


class Phase(enum.Enum):
    """The points of an engine's boot at which tkv may act, in boot order."""

    #: Engine arguments are being resolved; no model exists.
    CONFIG = "config"
    #: Weights are loaded and final.
    MODEL_LOADED = "model_loaded"
    #: The engine has fixed its KV budget; tkv's own bytes must already be booked.
    KV_BOOKED = "kv_booked"
    #: KV buffers exist; kernels can be warmed.
    KV_READY = "kv_ready"


class BudgetModel(enum.Enum):
    """How the engine sizes its KV pool, which decides how tkv books its bytes."""

    #: The engine profiles memory and hands over a byte budget.
    BYTES = "bytes"
    #: The engine fixes a token count from a per-token cell size first.
    TOKENS = "tokens"


@dataclass(frozen=True)
class EngineCaps:
    "Capabilities and supported features of a serving engine."

    #: Phases the engine reaches, a subset of :class:`Phase`.
    phases: frozenset[Phase]
    budget_model: BudgetModel
    #: Recent-ring layouts the engine's slot space admits: ``"lanes"`` when a
    #: sequence's positions are contiguous in slots, ``"slot_keyed"`` when they
    #: are not (page size 1).
    ring_layouts: frozenset[str] = frozenset()
    #: Page sizes validated on the engine; None when any page size is served.
    page_sizes: frozenset[int] | None = None
    #: Page sizes an MLA (latent KV) model is served at; None when any is.
    mla_page_sizes: frozenset[int] | None = None
    sliding_window: bool = False
    kv_sharing: bool = False
    tree_speculation: bool = False
    context_parallel: bool = False
    pipeline_parallel: bool = False
    #: The engine can supply activations for a first-boot calibration.
    calibration_bootstrap: bool = False
    #: Ring staging receives slots alone and cannot seed a pool from the prompt's Q/K.
    ring_slots_only: bool = False


@dataclass(frozen=True)
class DeploymentShape:
    """The geometry of one engine deployment, before any tkv memory is booked."""

    num_layers: int
    num_q_heads: int
    num_kv_heads: int
    head_dim: int
    page_size: int
    max_model_len: int
    max_num_seqs: int
    max_num_batched_tokens: int
    #: Tokens one speculative verify step carries per sequence; 0 without speculation.
    draft_tokens: int = 0
    #: Rows the largest captured graph runs; None when the engine captures none.
    max_capture_rows: int | None = None


@dataclass(frozen=True)
class LayerFacts:
    """One attention layer as the engine built it."""

    layer_id: int
    num_q_heads: int
    num_kv_heads: int
    head_dim: int
    #: Window of a sliding-window layer, None for full attention.
    sliding_window: int | None = None
    #: ``layer_id`` of the layer whose KV this one reads, None when it owns its KV.
    kv_shared_from: int | None = None
    #: The attention output is multiplied by a gate before ``o_proj``.
    output_gated: bool = False
    has_alibi: bool = False
    logits_soft_cap: float = 0.0
    #: The layer adds a low-rank relative-position bias to its logits
    #: (tkv.rel_bias.RelBias, supplied per call) and/or takes a per-token sink
    #: ([T, Hq] ``attn_sink``). Kernel builds differ (``_rb1``), so a boot that serves
    #: such a layer bakes and prewarms them; a route with no kernel for either is
    #: refused like one without soft-cap or ALiBi.
    has_rel_bias: bool = False
    has_token_sink: bool = False
    #: The attend route this layer is served on when no kernel on it applies a
    #: soft-cap, ALiBi, relative bias or per-token sink (a latent-MQA or MLA decode, an externally registered
    #: decode format), in the words a refusal names it with; None when every
    #: kernel the layer reaches does. A layer that sets either on such a route
    #: is refused rather than served with the modifier dropped.
    unscored_route: str | None = None
    #: Anything other than ``"decoder"`` is not served.
    attn_type: str = "decoder"


@dataclass(frozen=True)
class OProjTarget:
    """The output projection that can absorb a layer's V-side rotation."""

    #: The engine's projection module; its ``weight`` is rewritten in place.
    o_proj: Any
    num_heads: int
    head_size: int
    gated: bool = False


@runtime_checkable
class EngineAdapter(Protocol):
    "Interface implemented by serving-engine adapters."

    caps: EngineCaps

    def shape(self) -> DeploymentShape:
        """The deployment's geometry, once the engine knows it."""
        ...

    def layers(self) -> Iterable[LayerFacts]:
        """Every attention layer tkv serves, in layer order. Available once the
        model is loaded; may be iterated more than once."""
        ...

    def locate_o_proj(self, layer: LayerFacts) -> OProjTarget | None:
        "Return the target projection for a layer, if available."
        ...

    def pay(self, nbytes: int, *, label: str) -> int:
        "Book bytes outside the KV pool and return the amount booked."
        ...

    def bind_cache_dtype(self, name: str, torch_dtype: Any) -> None:
        """Make ``--kv-cache-dtype <name>`` valid and stored as ``torch_dtype``.
        Binding a name again replaces the earlier binding."""
        ...
