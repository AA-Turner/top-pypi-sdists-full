"""Hybrid ranking: reciprocal rank fusion of the dense, sparse and keyword lists, then recency, authority and
superseded adjustments (RFP 5.5(c), (e)). Pure functions, so ranking is unit-tested without a database.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Dict, List, Optional

from guardianhub.documents.models import Hit
from guardianhub.documents.profile import RetrievalSettings


def reciprocal_rank_fusion(lists: Dict[str, List[Hit]], *, k: int = 60,
                           weights: Optional[Dict[str, float]] = None) -> List[Hit]:
    """One list of hits, each scored sum(weight / (k + rank)) over the lists it appears in."""
    weights = weights or {}
    merged: Dict[str, Hit] = {}
    for name, hits in lists.items():
        w = weights.get(name, 1.0)
        if w <= 0:
            continue
        for rank, hit in enumerate(hits, start=1):
            cid = hit.chunk.chunk_id
            target = merged.get(cid)
            if target is None:
                target = Hit(chunk=hit.chunk, superseded=hit.superseded)
                merged[cid] = target
            target.scores[name] = hit.scores.get(name, 0.0)
            target.ranks[name] = rank
            target.scores["fused"] = target.scores.get("fused", 0.0) + w / (k + rank)
    return sorted(merged.values(), key=lambda h: -h.scores["fused"])


def _age_days(published: Optional[datetime], now: datetime) -> Optional[float]:
    if not published:
        return None
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    return max(0.0, (now - published).total_seconds() / 86400.0)


def adjust(hits: List[Hit], settings: RetrievalSettings, *, now: Optional[datetime] = None,
           base: str = "fused") -> List[Hit]:
    """final = base x (1 + recency + authority) x superseded penalty, re-sorted.

    recency = recency_weight x 0.5^(age / half-life), authority = authority_weight x (authority - 1),
    so a document of normal authority (1.0) and unknown date is left as it was."""
    now = now or datetime.now(timezone.utc)
    for h in hits:
        score = h.scores.get(base, 0.0)
        bonus = 0.0
        age = _age_days(h.chunk.published_at, now)
        if age is not None and settings.recency_half_life_days > 0:
            bonus += settings.recency_weight * math.pow(0.5, age / settings.recency_half_life_days)
        bonus += settings.authority_weight * (h.chunk.authority - 1.0)
        final = score * (1.0 + bonus)
        if h.superseded:
            final *= settings.superseded_penalty
        h.scores["final"] = final
    return sorted(hits, key=lambda h: -h.scores["final"])


def normalise_rerank(scores: List[float]) -> List[float]:
    """Cross-encoder logits -> 0..1 (sigmoid), so the refusal threshold means the same across models."""
    return [1.0 / (1.0 + math.exp(-s)) if not 0.0 <= s <= 1.0 else s for s in scores]
