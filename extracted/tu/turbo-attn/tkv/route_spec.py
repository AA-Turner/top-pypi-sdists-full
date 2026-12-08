# SPDX-License-Identifier: Apache-2.0
"""The route-relevant facts of one attention layer, fixed when the layer is built.

The planner, the bake, the boot warm-up and the dispatch decide a layer's kernel routes from one
:class:`LayerRouteSpec`, never from per-call state: a fact the dispatch sees and the planner does not
is a module the boot never builds. The one launch fact a route may add is the batch width, which a
captured graph fixes (the live context it does not): the planner, which does not know it, builds
every body some width takes.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any


def text_config(cfg: Mapping[str, Any]) -> dict[str, Any]:
    "An HF config with its ``text_config`` fields lifted over the top level (multimodal wrappers nest them)."
    text = cfg.get("text_config")
    if not isinstance(text, Mapping):
        return dict(cfg)
    return {**cfg, **{k: v for k, v in text.items() if v is not None}}


def model_config(model_path: str) -> dict[str, Any] | None:
    ":func:`text_config` of ``model_path``'s ``config.json``; None when it is missing or unreadable."
    try:
        with open(os.path.join(model_path, "config.json")) as f:
            return text_config(json.load(f))
    except (OSError, ValueError):
        return None


def verify_widths(num_spec_tokens: int, extra: Iterable[int] = ()) -> tuple[int, ...]:
    """The verify block widths a boot drafting up to ``num_spec_tokens`` launches: every depth up to it
    (the engine lowers the depth per step), and ``extra`` (a pass that verifies in fixed blocks, such as
    a drafter's shadow pass)."""
    rows = set(range(2, 2 + max(0, int(num_spec_tokens))))
    return tuple(sorted(rows | {int(m) for m in extra if int(m) > 1}))


@dataclass(frozen=True)
class LayerRouteSpec:
    """One attention layer's route-relevant facts.

    A field left None is not known where the spec is built (a bake plans for every card, ring width
    and window), and a route query then answers for any value of it.
    """

    head_dim: int
    d_pad: int
    num_heads: int
    num_kv_heads: int
    k_bits: int
    v_bits: int
    vq_k: bool = False
    vq_v: bool = False
    fused_oscar: bool = False
    rel_bias_form: int = 0
    sliding_window: int | None = 0
    ring_w: int | None = 0
    capability: tuple[int, int] | None = None
    device_name: str | None = None

    @property
    def gqa(self) -> int:
        return self.num_heads // self.num_kv_heads

    @property
    def vec_size(self) -> int:
        from tkv.core import lane_dim

        return lane_dim(self.d_pad) // 32


def device_facts(device: Any) -> tuple[tuple[int, int] | None, str | None]:
    "The capability and model name of a CUDA ``device``; ``(None, None)`` off CUDA."
    import torch

    device = torch.device(device)
    if device.type != "cuda" or not torch.cuda.is_available():
        return None, None
    major, minor = torch.cuda.get_device_capability(device)
    return (int(major), int(minor)), str(torch.cuda.get_device_name(device))
