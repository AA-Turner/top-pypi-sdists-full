from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from bitfab.cache_write_tokens import cache_write_tokens

LLM_USAGE = "llm_usage"
REALTIME_METRICS = "realtime_model_metrics"
USAGE_EVENT = "session_usage_updated"
CLOUD_TOKEN_METRIC = "gen_ai.client.token.usage"
CLOUD_TOKEN_COUNTS = {"input": "input_tokens", "output": "output_tokens"}
CACHE_WRITES = "input_cache_creation_tokens"
DETAIL_KEYS = {
    "input_cached_tokens": "cachedInputTokens",
    "input_audio_tokens": "inputAudioTokens",
    "input_text_tokens": "inputTextTokens",
    "input_image_tokens": "inputImageTokens",
    "input_cached_audio_tokens": "cachedInputAudioTokens",
    "input_cached_text_tokens": "cachedInputTextTokens",
    "input_cached_image_tokens": "cachedInputImageTokens",
    "output_audio_tokens": "outputAudioTokens",
    "output_text_tokens": "outputTextTokens",
}
COUNTS = ("input_tokens", "output_tokens", CACHE_WRITES, *DETAIL_KEYS)


@dataclass
class ImportedUsage:
    at: float | None
    context: dict[str, Any]


def _count(value: Any) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return value if math.isfinite(value) and value > 0 else 0


def _usage_context(
    provider: Any, model: Any, counts: Mapping[str, int | float]
) -> dict[str, Any] | None:
    if not counts["input_tokens"] and not counts["output_tokens"]:
        return None
    return {
        **({"provider": provider} if provider else {}),
        **({"model": model} if model else {}),
        "inputTokens": counts["input_tokens"],
        "outputTokens": counts["output_tokens"],
        **{key: counts[name] for name, key in DETAIL_KEYS.items() if counts[name]},
        **cache_write_tokens(counts[CACHE_WRITES]),
    }


def realtime_usage_context(metrics: Any) -> dict[str, Any] | None:
    if getattr(metrics, "type", None) != REALTIME_METRICS:
        return None
    given = getattr(metrics, "input_token_details", None)
    cached = getattr(given, "cached_tokens_details", None)
    produced = getattr(metrics, "output_token_details", None)
    metadata = getattr(metrics, "metadata", None)
    counts = {
        "input_tokens": getattr(metrics, "input_tokens", None),
        "output_tokens": getattr(metrics, "output_tokens", None),
        "input_cached_tokens": getattr(given, "cached_tokens", None),
        "input_audio_tokens": getattr(given, "audio_tokens", None),
        "input_text_tokens": getattr(given, "text_tokens", None),
        "input_image_tokens": getattr(given, "image_tokens", None),
        "input_cached_audio_tokens": getattr(cached, "audio_tokens", None),
        "input_cached_text_tokens": getattr(cached, "text_tokens", None),
        "input_cached_image_tokens": getattr(cached, "image_tokens", None),
        "output_audio_tokens": getattr(produced, "audio_tokens", None),
        "output_text_tokens": getattr(produced, "text_tokens", None),
    }
    return _usage_context(
        getattr(metadata, "model_provider", None),
        getattr(metadata, "model_name", None),
        {name: _count(counts.get(name)) for name in COUNTS},
    )


def _llm_totals(usage: Any) -> dict[tuple[str, str], dict[str, int | float]]:
    if not isinstance(usage, Sequence) or isinstance(usage, (str, bytes)):
        return {}
    return {
        (str(entry.get("provider") or ""), str(entry.get("model") or "")): {
            name: _count(entry.get(name)) for name in COUNTS
        }
        for entry in usage
        if isinstance(entry, Mapping) and entry.get("type") == LLM_USAGE
    }


def _running_totals(report: Mapping[str, Any]) -> list[tuple[float | None, Any]]:
    totals: list[tuple[float | None, Any]] = []
    events = report.get("events")
    for event in events if isinstance(events, list) else []:
        if not isinstance(event, Mapping) or event.get("type") != USAGE_EVENT:
            continue
        usage = event.get("usage")
        at = event.get("created_at")
        totals.append(
            (
                float(at) if isinstance(at, (int, float)) else None,
                usage.get("model_usage") if isinstance(usage, Mapping) else None,
            )
        )
    return [*totals, (None, report.get("usage"))]


def report_usage(report: Any) -> list[ImportedUsage]:
    if not isinstance(report, Mapping):
        return []
    used: list[ImportedUsage] = []
    counted: dict[tuple[str, str], dict[str, int | float]] = {}
    for at, usage in _running_totals(report):
        for (provider, model), total in _llm_totals(usage).items():
            before = counted.get((provider, model), dict.fromkeys(COUNTS, 0))
            context = _usage_context(
                provider,
                model,
                {name: max(total[name] - before[name], 0) for name in COUNTS},
            )
            counted[(provider, model)] = {
                name: max(total[name], before[name]) for name in COUNTS
            }
            if context is not None:
                used.append(ImportedUsage(at, context))
    return used


def cloud_usage(metrics: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    totals: dict[tuple[str, str], dict[str, Any]] = {}
    points = (metrics or {}).get("items")
    for point in points if isinstance(points, list) else []:
        if not isinstance(point, Mapping) or point.get("name") != CLOUD_TOKEN_METRIC:
            continue
        attributes = point.get("attributes")
        histogram = point.get("histogram")
        if not isinstance(attributes, Mapping) or not isinstance(histogram, Mapping):
            continue
        name = CLOUD_TOKEN_COUNTS.get(str(attributes.get("gen_ai.token.type")))
        if name is None:
            continue
        provider = str(attributes.get("gen_ai.provider.name") or "")
        model = str(attributes.get("gen_ai.request.model") or "")
        total = totals.setdefault(
            (provider, model),
            {
                "type": LLM_USAGE,
                "provider": provider,
                "model": model,
                "input_tokens": 0,
                "output_tokens": 0,
            },
        )
        total[name] += _count(histogram.get("sum"))
    return list(totals.values())
