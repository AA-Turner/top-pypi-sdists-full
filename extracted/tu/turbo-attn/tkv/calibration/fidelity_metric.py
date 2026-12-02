# SPDX-License-Identifier: Apache-2.0
"Compute sampled total variation and fidelity metrics."

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Sampler:
    """A sampler's truncation: ``temperature``, then ``top_k``, then ``top_p``."""

    temperature: float
    top_p: float
    top_k: int


#: The sampler the headline numbers are scored under
#: (``benchmarks/eval/paper_kv_ablation/paired_tvd.py``: ``TEMP, TOP_P, TOP_K``).
SERVED_SAMPLER = Sampler(temperature=1.0, top_p=0.95, top_k=20)

#: Forced positions before this one are not scored. See the module docstring.
FIRST_POSITION = 1


def sampled_distribution(
    ids: Sequence[int], probs: Sequence[float], sampler: Sampler = SERVED_SAMPLER
) -> dict[int, float]:
    "Build the sampler distribution from captured top tokens; requires at least top_k tokens."
    if len(ids) < sampler.top_k:
        raise ValueError(f"capture holds {len(ids)} tokens, the sampler keeps {sampler.top_k}")
    kept = sorted(zip(ids, probs, strict=True), key=lambda t: -t[1])[: sampler.top_k]
    weights = [max(p, 0.0) ** (1.0 / sampler.temperature) for _, p in kept]
    total = math.fsum(weights)
    if not total > 0.0:
        raise ValueError("the capture carries no probability mass")
    out: dict[int, float] = {}
    cum = 0.0
    for (tok, _), w in zip(kept, weights, strict=True):
        if cum >= sampler.top_p:
            break
        out[int(tok)] = w / total
        cum += w / total
    mass = math.fsum(out.values())
    return {t: p / mass for t, p in out.items()}


def tvd(p: dict[int, float], q: dict[int, float]) -> float:
    "Compute total variation distance between two distributions."
    return 0.5 * math.fsum(abs(p.get(t, 0.0) - q.get(t, 0.0)) for t in p.keys() | q.keys())


def position_tvd(ref, arm, sampler: Sampler = SERVED_SAMPLER) -> float:
    """Sampled TVD at one position from two ``PositionScore``-shaped captures
    (anything with ``topk_ids`` and ``topk_probs``)."""
    return tvd(
        sampled_distribution(ref.topk_ids, ref.topk_probs, sampler),
        sampled_distribution(arm.topk_ids, arm.topk_probs, sampler),
    )


def per_prompt_sampled_tvd(spec, reference, arm, sampler: Sampler = SERVED_SAMPLER) -> list[float]:
    "Compute mean sampled TVD per prompt, in spec order."
    if spec.first_position != FIRST_POSITION:
        raise ValueError(
            f"the fidelity metric drops positions before {FIRST_POSITION}; "
            f"the spec starts at {spec.first_position}"
        )
    want = spec.fingerprint()
    if reference.spec_fingerprint != want or arm.spec_fingerprint != want:
        raise ValueError("reference and arm were not scored under this spec")
    out = []
    for prompt, rp, ap in zip(spec.prompts, reference.prompts, arm.prompts, strict=True):
        vals = [
            position_tvd(rp.positions[i], ap.positions[i], sampler) for i in spec.positions(prompt)
        ]
        if not vals:
            raise ValueError(f"prompt {prompt.idx}: no scored position")
        out.append(math.fsum(vals) / len(vals))
    return out


def fidelity(tvd_value: float) -> float:
    """The headline figure, ``1 - TVD``."""
    return 1.0 - tvd_value
