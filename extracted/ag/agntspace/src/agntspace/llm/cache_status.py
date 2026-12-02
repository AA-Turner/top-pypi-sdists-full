"""Prompt-cache visibility (ARMS plan, Phase 5).

A chat turn re-sends the conversation's whole prompt. While the provider still
holds the start of it in its cache, those tokens cost a fraction of the input
price; once the cache expires, the next message pays to write it again. This
module answers, from the cost log, which of the two the next message in a
conversation will be and what each costs, and replays the last 30 days to show
whether a keep-warm ping or a longer cache would have saved money.

Pure functions over cost-log rows; thresholds in
``_meta/prompt-cache/config/cache.yaml``, prices in the model-routing
``pricing.yaml`` (``infra.cost_tracker.get_pricing``).
"""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Any

from agntspace.infra.cost_tracker import _derive_provider, get_pricing

SKILL = "prompt-cache"
CONFIG_FILE = "cache.yaml"


def load_config(skill_loader: Any) -> dict[str, Any]:
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        return {}
    return cfg if isinstance(cfg, dict) else {}


def _ts(value: str) -> datetime:
    """A cost-log timestamp; one written without an offset is UTC, like the rest."""
    dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def prices(model: str) -> dict[str, float] | None:
    """Per-1M prices for a model, or None for a free local model.

    Looks the model up as recorded, then without its provider prefix, then the
    pricing file's ``_default``. Cache prices fall back to the input price, as
    the cost tracker does."""
    if not model or "ollama" in model:
        return None
    table = get_pricing()
    entry = table.get(model) or table.get(model.split("/", 1)[-1]) or table.get("_default") or {}
    if not entry:
        return None
    price_in = float(entry.get("input", 0.0))
    return {
        "input": price_in,
        "cache_read": float(entry.get("cache_read", price_in)),
        "cache_write": float(entry.get("cache_write", price_in)),
    }


def prefix_tokens(row: dict[str, Any]) -> int:
    """The part of a call's prompt the cache holds: what it read from or wrote
    to the cache, or, for a miss on a provider that reports no writes, the
    whole input (what it would have read had the cache been warm)."""
    cached = int(row.get("cache_read_tokens") or 0) + int(row.get("cache_write_tokens") or 0)
    return cached or int(row.get("input_tokens") or 0)


def miss_price(model: str, price: dict[str, float], cfg: dict[str, Any]) -> float:
    """Per-1M price of a prefix token on a cache miss: the write price where the
    provider bills writes, else the input price."""
    billed = {str(p) for p in (cfg.get("write_billed") or [])}
    return price["cache_write"] if _derive_provider(model) in billed else price["input"]


def longest_hit_gaps(rows: list[dict[str, Any]]) -> dict[str, float]:
    """Per model, the longest pause after which a call in the same conversation
    still read from the cache: how long that model's cache has really lasted here."""
    by_conv: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("conversation_id"):
            by_conv.setdefault(r["conversation_id"], []).append(r)
    out: dict[str, float] = {}
    for calls in by_conv.values():
        calls.sort(key=lambda r: r["timestamp"])
        for prev, cur in zip(calls, calls[1:], strict=False):
            if int(cur.get("cache_read_tokens") or 0) <= 0:
                continue
            gap = (_ts(cur["timestamp"]) - _ts(prev["timestamp"])).total_seconds()
            model = str(cur.get("model") or "")
            out[model] = max(out.get(model, 0.0), gap)
    return out


def cache_state(
    last: dict[str, Any] | None, now: datetime, cfg: dict[str, Any], hit_gaps: dict[str, float],
) -> dict[str, Any]:
    """Whether the conversation's cached prefix is warm, and what resuming costs.

    ``state``: ``none`` (no cloud call yet, or a local model: nothing to cache
    or pay for), ``warm`` (within the provider's guaranteed minimum),
    ``likely_warm`` (past it, but within the longest gap this model has hit the
    cache after here), or ``cold``."""
    if not last:
        return {"state": "none"}
    model = str(last.get("model") or "")
    price = prices(model)
    provider = _derive_provider(model)
    if price is None:
        return {"state": "none", "model": model, "reason": "local_model"}
    tokens = prefix_tokens(last)
    age = max(0.0, (now - _ts(last["timestamp"])).total_seconds())
    guaranteed = float((cfg.get("guaranteed_seconds") or {}).get(provider, 0) or 0)
    observed = float(hit_gaps.get(model, 0.0))
    if guaranteed and age <= guaranteed:
        state, until = "warm", guaranteed
    elif observed and age <= observed:
        state, until = "likely_warm", observed
    else:
        state, until = "cold", 0.0
    return {
        "state": state,
        "model": model,
        "provider": provider,
        "last_call_at": last["timestamp"],
        "age_seconds": round(age),
        "seconds_left": round(until - age) if until else 0,
        "guaranteed_seconds": round(guaranteed),
        "longest_hit_gap_seconds": round(observed),
        "prefix_tokens": tokens,
        "resume_cost_warm_usd": tokens * price["cache_read"] / 1_000_000,
        "resume_cost_cold_usd": tokens * miss_price(model, price, cfg) / 1_000_000,
    }


def replay(rows: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    """Re-price the cached prefix of every conversation call under three policies.

    ``actual``: each call priced as it happened (a cache read when the call read
    from the cache, else a write). ``keep_warm``: idle gaps up to
    ``max_idle_seconds`` are bridged by pings every ``ping_interval_seconds``,
    each re-reading the prefix, so the next call reads. ``extended``: for
    providers under ``extended``, a cache lasting ``seconds`` whose writes cost
    ``write_multiplier`` x input. Only the cached prefix is priced; the rest of
    each call costs the same under every policy, so it cancels out."""
    kw = cfg.get("keep_warm") or {}
    interval = float(kw.get("ping_interval_seconds", 270))
    max_idle = float(kw.get("max_idle_seconds", 3600))
    extended = cfg.get("extended") or {}
    by_conv: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        if r.get("conversation_id"):
            by_conv.setdefault(r["conversation_id"], []).append(r)
    totals = {"actual": 0.0, "keep_warm": 0.0, "extended": 0.0}
    calls = pings = 0
    ext_applies = False
    for convo in by_conv.values():
        convo.sort(key=lambda r: r["timestamp"])
        prev = None
        for cur in convo:
            price = prices(str(cur.get("model") or ""))
            tokens = prefix_tokens(cur)
            if price is None or tokens <= 0:
                prev = cur
                continue
            calls += 1
            read = tokens * price["cache_read"] / 1_000_000
            write = tokens * miss_price(str(cur.get("model") or ""), price, cfg) / 1_000_000
            hit = int(cur.get("cache_read_tokens") or 0) > 0
            totals["actual"] += read if hit else write
            gap = (_ts(cur["timestamp"]) - _ts(prev["timestamp"])).total_seconds() if prev else math.inf
            # keep-warm
            if prev is not None and gap <= max_idle:
                n = int(gap // interval)
                pings += n
                totals["keep_warm"] += n * read + read
            else:
                if prev is not None:
                    n = int(max_idle // interval)
                    pings += n
                    totals["keep_warm"] += n * read
                totals["keep_warm"] += read if hit else write
            # extended cache
            ext = extended.get(_derive_provider(str(cur.get("model") or "")))
            if ext:
                ext_applies = True
                ext_write = tokens * price["input"] * float(ext.get("write_multiplier", 2.0)) / 1_000_000
                totals["extended"] += read if (prev is not None and gap <= float(ext.get("seconds", 3600))) else ext_write
            else:
                totals["extended"] += read if hit else write
            prev = cur
    return {
        "calls": calls,
        "conversations": len(by_conv),
        "pings": pings,
        "actual_usd": round(totals["actual"], 6),
        "keep_warm_usd": round(totals["keep_warm"], 6),
        "keep_warm_saving_usd": round(totals["actual"] - totals["keep_warm"], 6),
        "extended_applies": ext_applies,
        "extended_usd": round(totals["extended"], 6),
        "extended_saving_usd": round(totals["actual"] - totals["extended"], 6) if ext_applies else 0.0,
    }


# -- shared readers (the routes, and through them the UI and the CLI) ----------

async def _history(tracker: Any, cfg: dict[str, Any], now: datetime, days: int | None = None,
                   conversation_id: str | None = None) -> list[dict[str, Any]]:
    from datetime import timedelta

    span = int(days or cfg.get("history_days", 30))
    since = (now - timedelta(days=span)).isoformat()
    callers = [str(c) for c in (cfg.get("conversation_callers") or [])] or None
    return await tracker.conversation_calls(since, conversation_id=conversation_id, callers=callers)


async def conversation_cache(tracker: Any, cfg: dict[str, Any], conversation_id: str, now: datetime) -> dict[str, Any]:
    """The cache state of one conversation, with the lifetimes measured over all of them."""
    rows = await _history(tracker, cfg, now)
    mine = [r for r in rows if r.get("conversation_id") == conversation_id]
    if not mine:
        # Its last call may be older than the history window.
        mine = (await _history(tracker, cfg, now, days=3650, conversation_id=conversation_id))[-1:]
    return {"conversation_id": conversation_id, **cache_state(mine[-1] if mine else None, now, cfg, longest_hit_gaps(rows))}


async def cache_report(tracker: Any, cfg: dict[str, Any], now: datetime, days: int | None = None) -> dict[str, Any]:
    """The replay over the last ``days`` plus each model's measured cache lifetime."""
    span = int(days or cfg.get("history_days", 30))
    rows = await _history(tracker, cfg, now, days=span)
    guaranteed = cfg.get("guaranteed_seconds") or {}
    lifetimes = [
        {"model": model, "longest_hit_gap_seconds": round(gap),
         "guaranteed_seconds": int(guaranteed.get(_derive_provider(model), 0) or 0)}
        for model, gap in sorted(longest_hit_gaps(rows).items(), key=lambda kv: -kv[1])
    ]
    return {"days": span, **replay(rows, cfg), "lifetimes": lifetimes}
