from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def _field(value: Any, name: str) -> Any:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _positive_count(value: Any) -> int | float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if value > 0 else None


def cache_write_tokens(
    written: Any, written_for_longer: Any = None
) -> dict[str, int | float]:
    total = _positive_count(written)
    if total is None:
        return {}
    longer = _positive_count(written_for_longer)
    if longer is None:
        return {"cacheWriteInputTokens": total}
    return {
        "cacheWriteInputTokens": total,
        "cacheWriteExtendedInputTokens": min(longer, total),
    }


def anthropic_cache_write_tokens(usage: Any) -> dict[str, int | float]:
    return cache_write_tokens(
        _field(usage, "cache_creation_input_tokens"),
        _field(_field(usage, "cache_creation"), "ephemeral_1h_input_tokens"),
    )


def openai_cache_write_tokens(usage: Any) -> dict[str, int | float]:
    details = _field(usage, "prompt_tokens_details") or _field(
        usage, "input_tokens_details"
    )
    return cache_write_tokens(
        _field(details, "cache_write_tokens"),
        _field(_field(details, "cache_write_tokens_details"), "ttl_12h_tokens"),
    )


def bedrock_cache_write_tokens(usage: Any) -> dict[str, int | float]:
    by_lifetime = _field(usage, "cacheDetails")
    longer = next(
        (
            _field(written, "inputTokens")
            for written in (by_lifetime if isinstance(by_lifetime, list) else [])
            if _field(written, "ttl") == "1h"
        ),
        None,
    )
    return cache_write_tokens(_field(usage, "cacheWriteInputTokens"), longer)


def langchain_cache_write_tokens(
    input_token_details: Any,
) -> dict[str, int | float]:
    one_hour = _positive_count(_field(input_token_details, "ephemeral_1h_input_tokens"))
    five_minutes = _positive_count(
        _field(input_token_details, "ephemeral_5m_input_tokens")
    )
    combined = _positive_count(_field(input_token_details, "cache_creation"))
    return cache_write_tokens(
        max(combined or 0, (one_hour or 0) + (five_minutes or 0)), one_hour
    )
