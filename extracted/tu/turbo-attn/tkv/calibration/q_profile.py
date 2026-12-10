# SPDX-License-Identifier: Apache-2.0
"Capture per-channel Q profiles for calibration."

from __future__ import annotations

import contextlib
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

import torch


class QProfile:
    """Per-layer per-channel sum of squares of post-RoPE Q."""

    def __init__(self) -> None:
        self.sqsum: dict[int, torch.Tensor] = {}

    def add(self, layer_idx: int, q: torch.Tensor) -> None:
        "Accumulate a Q tensor's channel-wise sum of squares for a layer."
        x = q.detach().reshape(-1, q.shape[-1]).float()
        sq = (x * x).sum(0).cpu()
        prev = self.sqsum.get(layer_idx)
        self.sqsum[layer_idx] = sq if prev is None else prev + sq

    def write_into(self, capture_dir: str | Path) -> None:
        "Write the Q profile into the layer capture files in ``capture_dir``."
        for layer_idx, sq in sorted(self.sqsum.items()):
            f = Path(capture_dir) / f"layer_{layer_idx:02d}.pt"
            blob = torch.load(f, map_location="cpu")
            blob["q_sqsum"] = sq.contiguous()
            torch.save(blob, f)


def _hf_attention_modules(model: torch.nn.Module, layer_ids: set[int]) -> list[torch.nn.Module]:
    """The attention modules HF dispatches with ``layer_idx`` and an attn config."""
    return [
        m
        for m in model.modules()
        if isinstance(getattr(m, "layer_idx", None), int)
        and m.layer_idx in layer_ids
        and hasattr(getattr(m, "config", None), "_attn_implementation")
    ]


@contextlib.contextmanager
def capture_hf_query_profile(
    model: torch.nn.Module, layer_ids: Iterable[int], profile: QProfile
) -> Iterator[None]:
    "Capture post-RoPE Q during HF attention calls and restore patched functions on exit."
    wanted = set(layer_ids)
    mods = _hf_attention_modules(model, wanted)
    cfg = getattr(model, "config", None)
    text_cfg = cfg.get_text_config() if hasattr(cfg, "get_text_config") else cfg
    num_loops = max(1, int(getattr(text_cfg, "num_loops", 1) or 1))
    num_phys = len(mods) if num_loops > 1 else 0
    call_counts: dict[int, int] = {}

    def wrap(fn):
        def tapped(module, query, *args, **kwargs):
            idx = getattr(module, "layer_idx", None)
            if idx is not None and num_loops > 1 and num_phys > 0 and idx < num_phys:
                loop_idx = call_counts.get(idx, 0) % num_loops
                call_counts[idx] = loop_idx + 1
                idx = loop_idx * num_phys + idx
            if idx in wanted:
                profile.add(idx, query)
            return fn(module, query, *args, **kwargs)

        return tapped

    impls = {m.config._attn_implementation for m in mods} - {"eager", None}
    py_modules = {sys.modules[type(m).__module__] for m in mods}

    if impls:
        from transformers.modeling_utils import ALL_ATTENTION_FUNCTIONS

    restore_local: list[tuple[str, object]] = []
    restore_eager: list[tuple[object, object]] = []
    missing = object()
    try:
        for impl in impls:
            restore_local.append((impl, ALL_ATTENTION_FUNCTIONS._local_mapping.get(impl, missing)))
            ALL_ATTENTION_FUNCTIONS[impl] = wrap(ALL_ATTENTION_FUNCTIONS[impl])
        for pm in py_modules:
            orig = getattr(pm, "eager_attention_forward", None)
            if orig is not None:
                restore_eager.append((pm, orig))
                pm.eager_attention_forward = wrap(orig)
        yield
    finally:
        for pm, orig in restore_eager:
            pm.eager_attention_forward = orig
        for impl, prev in restore_local:
            if prev is missing:
                del ALL_ATTENTION_FUNCTIONS[impl]
            else:
                ALL_ATTENTION_FUNCTIONS[impl] = prev
