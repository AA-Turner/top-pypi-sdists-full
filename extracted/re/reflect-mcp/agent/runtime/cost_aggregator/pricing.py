# @scry.bind impl~ca010002 design.transcript-cost-aggregator~748c9396#4.1
"""Anthropic list-price table + deterministic cost arithmetic.

Per design.transcript-cost-aggregator §4.1 and §4.4, the
aggregator's core path is 100% deterministic: token counts in,
USD out, no LLM. This module is that arithmetic.

Rate table covers the models reflection actually uses today. The
table is a YAML-shape dict by design (per §4.4 — Anthropic list
prices stay PR-updatable in code; per-tenant rate cards are a
future DB concern outside Phase 1).

Per-token rates are in USD per million tokens, matching
Anthropic's published pricing convention. The conversion to
absolute USD per call is

    cost = (tokens / 1_000_000) * rate_per_mtok

summed across the four usage buckets:

    input        — non-cache input tokens
    cache_create — cache_creation_input_tokens (5m + 1h together)
    cache_read   — cache_read_input_tokens
    output       — output_tokens

The cache-creation rate is 1.25x input (5m TTL) or 2.0x input
(1h TTL); we apply the 5m rate by default because reflection's
prompt cache convention uses 5m TTLs throughout. The 1h
distinction surfaces in transcripts when set; if a wake's usage
block carries an ``ephemeral_5m_input_tokens`` /
``ephemeral_1h_input_tokens`` split, callers can pass them
separately. For Phase 1 we collapse to a single
``cache_creation_input_tokens`` total under the 5m rate.

Unknown models: ``get_rate_card`` returns ``None`` and
``compute_cost_usd`` returns ``None``. Callers should treat None
as "cost unknown" and store NULL rather than zero in the ledger —
zero must mean zero, not "unknown".

``get_rate_card`` handles region-prefixed Bedrock IDs
(e.g. ``us.anthropic.claude-sonnet-4-6-v1:0``) by scanning for
a known base-name as a substring, mirroring ``wake.py``'s
``_get_model_pricing`` strategy.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ModelRateCard:
    """Per-million-token rates for one Anthropic model."""

    input_per_mtok: float
    output_per_mtok: float
    cache_creation_5m_per_mtok: float
    cache_creation_1h_per_mtok: float
    cache_read_per_mtok: float


# Anthropic list prices. Updated by PR when Anthropic publishes
# new pricing. Per design §4.4 this YAML-shape table is the
# public, PR-versioned half of the cost basis; per-tenant
# overrides are a future DB concern (Phase 3).
#
# This is the only price table. agent/runtime/wake.py derives its
# per-token table (_MODEL_PRICING) from it, so a model is added here
# and nowhere else.
#
# Source: platform.claude.com/docs/en/about-claude/pricing, read
# 2026-12-26 for every claude-* entry except claude-sonnet-4-7 and
# claude-haiku-4-7, which that page does not list.
#
# Cache-write: 1.25× input (5m TTL), 2.0× input (1h TTL).
# Cache-read:  0.10× input, except where an entry says otherwise.
ANTHROPIC_LIST_RATES: dict[str, ModelRateCard] = {
    # ---- Models reflection actually runs (added 2026-12-12) ----
    "claude-sonnet-4-6": ModelRateCard(
        input_per_mtok=3.00,
        output_per_mtok=15.00,
        cache_creation_5m_per_mtok=3.75,    # 1.25x input
        cache_creation_1h_per_mtok=6.00,    # 2.0x input
        cache_read_per_mtok=0.30,           # 0.10x input
    ),
    "claude-sonnet-5-5": ModelRateCard(
        input_per_mtok=2.00,
        output_per_mtok=10.00,
        cache_creation_5m_per_mtok=2.50,
        cache_creation_1h_per_mtok=4.00,
        cache_read_per_mtok=0.10,
    ),
    "claude-sonnet-5-6": ModelRateCard(
        input_per_mtok=2.00,
        output_per_mtok=10.00,
        cache_creation_5m_per_mtok=2.50,
        cache_creation_1h_per_mtok=4.00,
        cache_read_per_mtok=0.10,           # 0.05x input
    ),
    # Haiku 4.5 is a rung of model-ladder.yaml.
    "claude-haiku-4-5": ModelRateCard(
        input_per_mtok=1.00,
        output_per_mtok=5.00,
        cache_creation_5m_per_mtok=1.25,
        cache_creation_1h_per_mtok=2.00,
        cache_read_per_mtok=0.10,
    ),
    "claude-fable-5-2": ModelRateCard(
        input_per_mtok=8.00,
        output_per_mtok=40.00,
        cache_creation_5m_per_mtok=10.00,
        cache_creation_1h_per_mtok=16.00,
        cache_read_per_mtok=0.20,           # 0.025x input
    ),
    # Prompts over 100k tokens use LONG_CONTEXT_RATES below.
    "claude-haiku-5-5": ModelRateCard(
        input_per_mtok=0.10,
        output_per_mtok=0.50,
        cache_creation_5m_per_mtok=0.125,
        cache_creation_1h_per_mtok=0.20,
        cache_read_per_mtok=0.01,
    ),
    "claude-opus-5-5": ModelRateCard(
        input_per_mtok=4.00,
        output_per_mtok=20.00,
        cache_creation_5m_per_mtok=5.00,
        cache_creation_1h_per_mtok=8.00,
        cache_read_per_mtok=0.20,
    ),
    # ---- Prior entries (originally 2026-05-20; verified 2026-12-12) ----
    "claude-opus-4-7": ModelRateCard(
        input_per_mtok=5.00,
        output_per_mtok=25.00,
        cache_creation_5m_per_mtok=6.25,   # 1.25x input
        cache_creation_1h_per_mtok=10.00,  # 2.0x input
        cache_read_per_mtok=0.50,          # 0.10x input
    ),
    "claude-sonnet-4-7": ModelRateCard(
        input_per_mtok=3.00,
        output_per_mtok=15.00,
        cache_creation_5m_per_mtok=3.75,
        cache_creation_1h_per_mtok=6.00,
        cache_read_per_mtok=0.30,
    ),
    "claude-haiku-4-7": ModelRateCard(
        input_per_mtok=0.80,
        output_per_mtok=4.00,
        cache_creation_5m_per_mtok=1.00,
        cache_creation_1h_per_mtok=1.60,
        cache_read_per_mtok=0.08,
    ),
    # ---- OpenAI models run through OpenRouter (non-Claude wakes) ----
    # OpenRouter bills at OpenAI list price; OpenAI has no cache-write
    # charge, so both cache-creation rates equal the input rate, and
    # cached input is 0.5x input. List prices as of 2026-12-21 (not
    # re-verified against openrouter.ai/models that day).
    "openai/gpt-4o": ModelRateCard(
        input_per_mtok=2.50,
        output_per_mtok=10.00,
        cache_creation_5m_per_mtok=2.50,
        cache_creation_1h_per_mtok=2.50,
        cache_read_per_mtok=1.25,
    ),
    "openai/gpt-4o-mini": ModelRateCard(
        input_per_mtok=0.15,
        output_per_mtok=0.60,
        cache_creation_5m_per_mtok=0.15,
        cache_creation_1h_per_mtok=0.15,
        cache_read_per_mtok=0.075,
    ),
    # ---- Open-weight model of the question 1118 trial ----
    # DeepSeek's own endpoint on OpenRouter, read 2026-12-27. OpenRouter
    # usually routes to a cheaper provider, so this is on the high side.
    # No cache-write charge: cache creation is priced as input.
    "deepseek/deepseek-v4.1-flash-1214": ModelRateCard(
        input_per_mtok=0.15,
        output_per_mtok=0.60,
        cache_creation_5m_per_mtok=0.15,
        cache_creation_1h_per_mtok=0.15,
        cache_read_per_mtok=0.003,
    ),
    # ---- Model of the question 1135 trial (reflect-worker-qwen) ----
    # Alibaba's endpoint on OpenRouter, the only provider, read 2026-12-27.
    "qwen/qwen4-max": ModelRateCard(
        input_per_mtok=1.425,
        output_per_mtok=4.275,
        cache_creation_5m_per_mtok=1.78125,
        cache_creation_1h_per_mtok=1.78125,
        cache_read_per_mtok=0.07125,
    ),
}


# Models whose price depends on the length of one request's prompt
# (input + cache writes + cache reads). A request over the threshold is
# priced entirely at these rates, cache hits included.
LONG_CONTEXT_RATES: dict[str, tuple[int, ModelRateCard]] = {
    "claude-haiku-5-5": (100_000, ModelRateCard(
        input_per_mtok=0.50,
        output_per_mtok=2.50,
        cache_creation_5m_per_mtok=0.625,
        cache_creation_1h_per_mtok=1.00,
        cache_read_per_mtok=0.05,
    )),
}


def rate_key(model: str) -> Optional[str]:
    """The ANTHROPIC_LIST_RATES key that prices *model*, or None.

    Handles region-prefixed Bedrock IDs
    (e.g. ``us.anthropic.claude-sonnet-4-6-v1:0``) by scanning for
    a known base name within the string, so future region variants
    are covered without updating a list.
    """
    if model in ANTHROPIC_LIST_RATES:
        return model
    lower = model.lower()
    # Longest key first so "openai/gpt-4o-mini-2024-07-18" is not priced
    # as gpt-4o.
    for key in sorted(ANTHROPIC_LIST_RATES, key=len, reverse=True):
        if key in lower:
            return key
    return None


def get_rate_card(model: str) -> Optional[ModelRateCard]:
    """Return the rate card for *model*, or None if unknown.

    Returns None for truly unknown models. Callers must NOT treat
    None as zero — store NULL in the ledger instead.
    """
    key = rate_key(model)
    return None if key is None else ANTHROPIC_LIST_RATES[key]


def _cost(rates: ModelRateCard, buckets: dict) -> float:
    return (
        buckets.get("input_tokens", 0) * rates.input_per_mtok
        + buckets.get("output_tokens", 0) * rates.output_per_mtok
        + buckets.get("cache_creation_5m_tokens", 0)
        * rates.cache_creation_5m_per_mtok
        + buckets.get("cache_creation_1h_tokens", 0)
        * rates.cache_creation_1h_per_mtok
        + buckets.get("cache_read_tokens", 0) * rates.cache_read_per_mtok
    ) / 1_000_000.0


def long_context_extra_usd(model: str, buckets: dict) -> float:
    """What one request costs above the base rate, for its prompt length.

    *buckets* are the token counts of ONE request. ``compute_cost_usd``
    prices totals at the base rate and cannot know how long each prompt
    was, so a caller that sums requests adds this for each of them.
    0.0 for a model without a long-context tier and for a short prompt.
    """
    key = rate_key(model)
    tier = LONG_CONTEXT_RATES.get(key) if key else None
    if tier is None:
        return 0.0
    prompt = sum(buckets.get(k, 0) for k in (
        "input_tokens", "cache_creation_5m_tokens",
        "cache_creation_1h_tokens", "cache_read_tokens"))
    if prompt <= tier[0]:
        return 0.0
    return _cost(tier[1], buckets) - _cost(ANTHROPIC_LIST_RATES[key], buckets)


def compute_cost_usd(
    *,
    model: str,
    input_tokens: int = 0,
    cache_creation_5m_tokens: int = 0,
    cache_creation_1h_tokens: int = 0,
    cache_read_tokens: int = 0,
    output_tokens: int = 0,
) -> Optional[float]:
    """Deterministic cost arithmetic — tokens in, USD out.

    No tokens cost 0.0 whatever the model: the CLI writes its error
    notices as messages of model ``<synthetic>`` with zero usage, and
    one of them must not blank a whole wake's cost.

    Returns None for unknown models with tokens (logs a warning). None means
    "cost unknown"; callers must NOT silently treat it as 0.0.

    All four token buckets contribute separately because each has
    its own per-mtok rate. Inputs are integer token counts. Totals are
    priced at the base rate; see ``long_context_extra_usd``.

    Pure function modulo the warning log; no other I/O. Called by
    ``parser.parse_transcript`` and may be used standalone.
    """
    if not any((input_tokens, output_tokens, cache_creation_5m_tokens,
                cache_creation_1h_tokens, cache_read_tokens)):
        return 0.0
    rates = get_rate_card(model)
    if rates is None:
        logger.warning(
            "cost_aggregator: unknown model %r — cost_usd will be NULL",
            model,
        )
        return None
    return _cost(rates, {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_creation_5m_tokens": cache_creation_5m_tokens,
        "cache_creation_1h_tokens": cache_creation_1h_tokens,
        "cache_read_tokens": cache_read_tokens,
    })


__all__ = [
    "ANTHROPIC_LIST_RATES",
    "LONG_CONTEXT_RATES",
    "ModelRateCard",
    "compute_cost_usd",
    "get_rate_card",
    "long_context_extra_usd",
    "rate_key",
]
