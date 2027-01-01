# @scry.bind impl~ca010003 design.transcript-cost-aggregator~748c9396#3
"""Deterministic transcript.jsonl parser.

Per design §3 (Per-transcript pass): stream the wake's
``transcript.jsonl`` line-by-line, filter to AssistantMessages,
sum token counts across the file, detect model, and return one
canonical ``WakeUsage`` dataclass per transcript.

Transcript format (the shape produced by the Claude Agent SDK
wake loop and persisted at
``agent/runtime/wakes/<track>/<wake-id>/transcript.jsonl``):

  Each line is a JSON object with ``type`` (one of
  ``UserMessage``, ``AssistantMessage``, ``ToolUseBlock``, etc.).
  ``AssistantMessage`` lines carry ``model`` and ``usage`` keys,
  where ``usage`` is the Anthropic API usage block:

      {
        "input_tokens": 1234,
        "cache_creation_input_tokens": 567,
        "cache_read_input_tokens": 8910,
        "output_tokens": 234
      }

  Older or experimental transcripts may carry
  ``cache_creation`` split into ``ephemeral_5m_input_tokens``
  and ``ephemeral_1h_input_tokens``. We coalesce both shapes.

The parser is robust to:
  - empty lines (skipped),
  - non-JSON lines (logged, skipped — never crashes a backfill),
  - mixed model wakes (records primary_model = most-tokens model
    and also returns per-model breakouts).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .pricing import compute_cost_usd, long_context_extra_usd


class TranscriptParseError(Exception):
    """Raised when a transcript file is missing or unreadable.

    Per-line JSON errors are tolerated (logged + skipped); whole-
    file errors raise.
    """


@dataclass(frozen=True)
class PerModelUsage:
    """Token + cost rollup for one model within a single wake."""

    model: str
    input_tokens: int
    cache_creation_5m_tokens: int
    cache_creation_1h_tokens: int
    cache_read_tokens: int
    output_tokens: int
    assistant_turns: int
    cost_usd: Optional[float]  # None = unknown model


@dataclass(frozen=True)
class WakeUsage:
    """One wake's complete usage summary.

    Fields mirror design §3 Per-row schema, minus the rate-card /
    tenant columns the ledger layer adds. The aggregator's
    canonical per-wake projection.

    ``cost_usd`` is None when the wake's primary model is unknown
    (the transcript carried a model name not in the price table).
    Callers must store NULL rather than 0 for such rows — zero
    means zero cost, not "unknown".
    """

    primary_model: str
    input_tokens: int
    cache_creation_5m_tokens: int
    cache_creation_1h_tokens: int
    cache_read_tokens: int
    output_tokens: int
    assistant_turns: int
    peak_context_tokens: int
    cost_usd: Optional[float]  # None = unknown model
    per_model: tuple[PerModelUsage, ...] = field(default_factory=tuple)

    @property
    def total_tokens(self) -> int:
        return (
            self.input_tokens
            + self.cache_creation_5m_tokens
            + self.cache_creation_1h_tokens
            + self.cache_read_tokens
            + self.output_tokens
        )


def _extract_usage(message: dict) -> Optional[dict]:
    """Return the usage dict from an AssistantMessage, or None.

    Accepts three shapes the Claude Agent SDK has shipped:

      - Top-level: ``{usage: {...}}`` (early test shape).
      - Nested ``message`` envelope: ``{message: {usage: {...}}}``
        (mirror of Anthropic API responses).
      - Nested ``data`` envelope: ``{data: {usage: {...}}}`` (current
        SDK ``Message`` event shape circa 2026-05).  This is the
        canonical on-disk shape for ``transcript.jsonl`` today.
    """
    if "usage" in message and isinstance(message["usage"], dict):
        return message["usage"]
    for key in ("message", "data"):
        inner = message.get(key)
        if isinstance(inner, dict) and isinstance(
            inner.get("usage"), dict
        ):
            return inner["usage"]
    return None


def _extract_model(message: dict) -> Optional[str]:
    if isinstance(message.get("model"), str):
        return message["model"]
    for key in ("message", "data"):
        inner = message.get(key)
        if isinstance(inner, dict) and isinstance(
            inner.get("model"), str
        ):
            return inner["model"]
    return None


def _normalize_usage(usage: dict) -> dict[str, int]:
    """Coalesce the variant cache-token shapes into one dict.

    Returns int values for every bucket (defaulting to 0). The
    5m / 1h split is preserved if present; otherwise the entire
    cache_creation block is treated as 5m (which matches
    reflection's prompt-cache TTL convention).
    """
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)

    cache_creation_total = int(
        usage.get("cache_creation_input_tokens") or 0
    )
    cache_5m = int(usage.get("ephemeral_5m_input_tokens") or 0)
    cache_1h = int(usage.get("ephemeral_1h_input_tokens") or 0)
    if not cache_5m and not cache_1h:
        # No split provided; assign all cache_creation to 5m
        # bucket (the substrate's default TTL).
        cache_5m = cache_creation_total

    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_creation_5m_tokens": cache_5m,
        "cache_creation_1h_tokens": cache_1h,
        "cache_read_tokens": cache_read,
    }


def parse_transcript(transcript_path: Path) -> WakeUsage:
    """Parse one ``transcript.jsonl`` file into a WakeUsage.

    Streams the file line-by-line; ignores per-line parse errors
    so a malformed message in the middle of a 50MB transcript
    does not abandon the rest of the wake's data.
    """
    transcript_path = Path(transcript_path)
    if not transcript_path.exists():
        raise TranscriptParseError(
            f"transcript not found: {transcript_path}"
        )

    # Aggregates keyed by model — one PerModelUsage per model
    # observed in the file.
    by_model: dict[str, dict] = {}
    peak_context = 0
    total_turns = 0

    try:
        fh = transcript_path.open("r", encoding="utf-8")
    except OSError as exc:  # pragma: no cover — IO error
        raise TranscriptParseError(
            f"cannot open {transcript_path}: {exc}"
        ) from exc

    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                # Skip — design §3 explicitly tolerates partial
                # corruption rather than failing the whole walk.
                continue
            if not isinstance(msg, dict):
                continue
            msg_type = msg.get("type")
            if msg_type != "AssistantMessage" and msg_type != "assistant":
                # Accept SDK-variant names — both shipped at
                # different times in reflection's transcript
                # history.
                continue
            usage = _extract_usage(msg)
            if not usage:
                continue
            model = _extract_model(msg) or "unknown"
            buckets = _normalize_usage(usage)

            slot = by_model.setdefault(
                model,
                {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cache_creation_5m_tokens": 0,
                    "cache_creation_1h_tokens": 0,
                    "cache_read_tokens": 0,
                    "assistant_turns": 0,
                    "long_context_extra_usd": 0.0,
                },
            )
            for k, v in buckets.items():
                slot[k] += v
            slot["long_context_extra_usd"] += long_context_extra_usd(
                model, buckets
            )
            slot["assistant_turns"] += 1
            total_turns += 1

            # Peak context = high-water mark of (input + cache_*
            # tokens) on any single assistant message.
            this_context = (
                buckets["input_tokens"]
                + buckets["cache_creation_5m_tokens"]
                + buckets["cache_creation_1h_tokens"]
                + buckets["cache_read_tokens"]
            )
            if this_context > peak_context:
                peak_context = this_context

    if not by_model:
        # No assistant messages found — return a zero record so
        # the ledger has a row reflecting "transcript existed but
        # produced no billable assistant traffic".
        return WakeUsage(
            primary_model="unknown",
            input_tokens=0,
            cache_creation_5m_tokens=0,
            cache_creation_1h_tokens=0,
            cache_read_tokens=0,
            output_tokens=0,
            assistant_turns=0,
            peak_context_tokens=0,
            cost_usd=0.0,
            per_model=(),
        )

    # Pick primary_model = most total tokens.
    def _model_total(b: dict) -> int:
        return (
            b["input_tokens"]
            + b["output_tokens"]
            + b["cache_creation_5m_tokens"]
            + b["cache_creation_1h_tokens"]
            + b["cache_read_tokens"]
        )

    primary_model = max(by_model, key=lambda m: _model_total(by_model[m]))

    per_model_rows = []
    sum_input = 0
    sum_output = 0
    sum_5m = 0
    sum_1h = 0
    sum_read = 0
    # None if any per-model cost is None (unknown model); otherwise float.
    sum_cost: Optional[float] = 0.0
    for model, b in by_model.items():
        cost = compute_cost_usd(
            model=model,
            input_tokens=b["input_tokens"],
            cache_creation_5m_tokens=b["cache_creation_5m_tokens"],
            cache_creation_1h_tokens=b["cache_creation_1h_tokens"],
            cache_read_tokens=b["cache_read_tokens"],
            output_tokens=b["output_tokens"],
        )
        if cost is not None:
            cost += b["long_context_extra_usd"]
        per_model_rows.append(
            PerModelUsage(
                model=model,
                input_tokens=b["input_tokens"],
                cache_creation_5m_tokens=b["cache_creation_5m_tokens"],
                cache_creation_1h_tokens=b["cache_creation_1h_tokens"],
                cache_read_tokens=b["cache_read_tokens"],
                output_tokens=b["output_tokens"],
                assistant_turns=b["assistant_turns"],
                cost_usd=cost,
            )
        )
        sum_input += b["input_tokens"]
        sum_output += b["output_tokens"]
        sum_5m += b["cache_creation_5m_tokens"]
        sum_1h += b["cache_creation_1h_tokens"]
        sum_read += b["cache_read_tokens"]
        if cost is None:
            sum_cost = None  # propagate unknown — partial sums mislead
        elif sum_cost is not None:
            sum_cost += cost

    return WakeUsage(
        primary_model=primary_model,
        input_tokens=sum_input,
        cache_creation_5m_tokens=sum_5m,
        cache_creation_1h_tokens=sum_1h,
        cache_read_tokens=sum_read,
        output_tokens=sum_output,
        assistant_turns=total_turns,
        peak_context_tokens=peak_context,
        cost_usd=sum_cost,
        per_model=tuple(per_model_rows),
    )


__all__ = [
    "PerModelUsage",
    "TranscriptParseError",
    "WakeUsage",
    "parse_transcript",
]
