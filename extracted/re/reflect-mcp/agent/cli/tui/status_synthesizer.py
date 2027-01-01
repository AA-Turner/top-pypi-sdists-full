"""Status synthesizer — Haiku-powered live-status slot for the TailScreen bar.

Architecture:
  - Routes LLM calls through agent.lib.llm.acomplete() so all credential
    schemes (proxy, api, cli, aws_bedrock) work transparently.
  - Pure function: input is a list of recent display lines, output is a string.
  - Caller (TailScreen) owns the timer and the async loop.
  - Cost is tracked separately in /tmp/reflect-tail-synthesizer-cost.json so
    it does not pollute the per-wake cost line.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Optional

_COST_FILE = Path("/tmp/reflect-tail-synthesizer-cost.json")

_HAIKU_MODEL = "claude-haiku-4-5-20251001"

# Haiku 4.5 pricing (approximate, per 1M tokens)
_HAIKU_INPUT_PER_TOKEN = 0.80 / 1_000_000
_HAIKU_OUTPUT_PER_TOKEN = 4.00 / 1_000_000

_SYSTEM_PROMPT = (
    "You are summarizing a coding agent's current activity in a status bar.\n"
    "Read the recent thinking/tool log below. Output a single short title\n"
    "(max 50 characters, no quotes, no period) describing what the agent\n"
    "is doing right now. Prefer present-progressive (\"editing X\",\n"
    "\"searching Y\", \"writing dossier on Z\"). Be specific about the artifact\n"
    "in play when possible. No emoji."
)

_MAX_LINES = 30
_MAX_INPUT_CHARS = 8000  # ~2K tokens at ~4 chars/token
_MAX_OUTPUT_CHARS = 50


def _load_cost() -> dict:
    try:
        return json.loads(_COST_FILE.read_text())
    except (OSError, json.JSONDecodeError):
        return {"total_usd": 0.0, "calls": 0, "session_start": time.time()}


def _save_cost(data: dict) -> None:
    try:
        _COST_FILE.write_text(json.dumps(data, indent=2))
    except OSError:
        pass


def _record_cost(input_tokens: int, output_tokens: int) -> None:
    data = _load_cost()
    usd = input_tokens * _HAIKU_INPUT_PER_TOKEN + output_tokens * _HAIKU_OUTPUT_PER_TOKEN
    data["total_usd"] = data.get("total_usd", 0.0) + usd
    data["calls"] = data.get("calls", 0) + 1
    data["last_call_usd"] = usd
    data["last_call_ts"] = time.time()
    _save_cost(data)


class StatusSynthesizer:
    """Synthesizes a one-line status title from recent transcript lines.

    Usage:
        synth = StatusSynthesizer()
        title = await synth.synthesize(display_lines)

    Thread-safe for the asyncio single-thread model (no locking needed).
    Routes through agent.lib.llm.acomplete() — works under all credential
    schemes (proxy, api, cli, aws_bedrock).
    """

    def __init__(self) -> None:
        self._last_input_hash: Optional[str] = None
        self._last_result: Optional[str] = None

    def _build_input(self, display_lines: list[str]) -> str:
        """Build the recent-history log for Haiku.

        Takes the last _MAX_LINES lines, formats as plain text, truncates
        from the head if over the char cap.
        """
        recent = display_lines[-_MAX_LINES:]
        text = "\n".join(recent)
        if len(text) > _MAX_INPUT_CHARS:
            text = text[-_MAX_INPUT_CHARS:]
        return text.strip()

    async def synthesize(self, display_lines: list[str]) -> Optional[str]:
        """Return a synthesized status string, or None if nothing to say.

        Caches by input hash — skips the API call if lines haven't changed.
        Raises on network/API errors; caller should catch and keep last value.
        """
        if not display_lines:
            return None

        user_text = self._build_input(display_lines)
        if not user_text:
            return None

        # Cache hit
        input_hash = hashlib.sha256(user_text.encode()).hexdigest()[:16]
        if input_hash == self._last_input_hash and self._last_result is not None:
            return self._last_result

        from agent.lib.llm import acomplete as llm_acomplete
        result_text = await llm_acomplete(
            user_text,
            model=_HAIKU_MODEL,
            max_tokens=80,
            timeout_s=10.0,
            system=_SYSTEM_PROMPT,
        )

        self._last_input_hash = input_hash
        self._last_result = result_text
        return result_text

    def _call_api(self, user_text: str) -> str:
        """Legacy sync path (kept for compatibility; not called by synthesize)."""
        from agent.lib.llm import complete as llm_complete
        text = llm_complete(
            user_text,
            model=_HAIKU_MODEL,
            max_tokens=80,
            timeout_s=10.0,
            system=_SYSTEM_PROMPT,
        ).strip()
        if len(text) > _MAX_OUTPUT_CHARS:
            text = text[:_MAX_OUTPUT_CHARS - 1] + "…"
        return text
