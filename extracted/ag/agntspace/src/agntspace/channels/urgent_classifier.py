"""LLM-driven urgent-passthrough classifier for messaging channels.

Architectural commitment (locked 2026-05-27):

When a friend writes the agent in dedicated/answering mode, the system
must decide whether to forward the message to the owner's self-chat for
immediate attention. The legacy gate at `main.py:handle_channel_message`
used `contains_any(text, urgency_keywords)` — a substring match against
a multilingual YAML — which catches obvious cases but is structurally
blind to implicit urgency. A friend writing "his mother just had a
stroke, can you reach him?" never matches a keyword and would silently
fail to forward, even as the agent's reply ("I'll let Wolf know right
away") promises the owner will hear about it.

This module closes that gap with a small fast-tier LLM call. Architecture:

  - LLM classifier is the PRIMARY signal. Sees the friend's message,
    the sender, and the agent's planned reply. Returns strict JSON
    `{"urgent_forward": bool, "reasoning": "..."}`.
  - Keyword `contains_any` is the FALLBACK only when the classifier
    fails, times out, or returns malformed JSON. Worst-case behaviour
    is identical to the pre-classifier state — no regression possible.
  - Classifier intended to run in PARALLEL with the reply turn via
    `asyncio.gather`, so friend-perceived latency is unchanged.
  - Skill substrate at `_meta` of `core/channel-protocol/config/urgency-classifier.yaml`
    owns every knob (Rule 12). Tuning = YAML edit + restart, never
    a Python change.
  - Fail-soft at every boundary. The classifier MUST NOT raise into
    the caller; broken classifier always degrades to keyword fallback.

Returned shape `ClassifierResult` carries (source, urgent, reasoning).
Source ∈ {"llm", "keyword_fallback", "default_safe", "disabled"} so
the caller can log disagreement and the user can tune the substrate
based on real observed conditions.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from typing import Any

from agntspace.infra.language_patterns import contains_any, load_keywords

log = logging.getLogger(__name__)


# Sentinel values for ClassifierResult.source. Closed enum tagged
# inline below — extending requires a deliberate code change.
SOURCE_LLM = "llm"  # arch:deterministic — classifier emitted a valid JSON answer
SOURCE_KEYWORD_FALLBACK = "keyword_fallback"  # arch:deterministic — LLM unavailable/malformed; fell back to urgency.yaml
SOURCE_DEFAULT_SAFE = "default_safe"  # arch:deterministic — fallback disabled in config; default to NOT forwarding
SOURCE_DISABLED = "disabled"  # arch:deterministic — classifier disabled via YAML; pure keyword path

# Default config used when the skill YAML is missing or malformed. Mirrors
# the shipped urgency-classifier.yaml so production behaviour does not
# silently change when the skill substrate breaks.
_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback for missing/broken YAML
    "enabled": True,
    "model_tier": "fast",
    "timeout_seconds": 8.0,
    "max_tokens": 80,
    "temperature": 0.1,
    "log_disagreement": True,
    "fallback_to_keywords_on_failure": True,
    "prompt_template": (
        "You are a one-shot classifier deciding whether a WhatsApp message from a friend "
        "should be forwarded to the owner's self-chat for immediate attention.\n\n"
        "Friend's name: {sender}\n"
        "Friend's message: \"{friend_text}\"\n"
        "Agent's planned reply: \"{agent_reply}\"\n\n"
        "Set urgent_forward=true for: explicit ask for owner, emergency, time-bound demand, "
        "implicit urgency, or owner-specific request the agent cannot handle.\n"
        "Set urgent_forward=false for: casual chat, gratitude, general questions, social messages.\n\n"
        "Respond with ONLY JSON (no preamble): "
        "{{\"urgent_forward\": true_or_false, \"reasoning\": \"<one sentence>\"}}"
    ),
}


@dataclass(frozen=True)
class ClassifierResult:
    """Closed-shape result from the urgent-passthrough classifier.

    Frozen so callers can't accidentally mutate the source attribution
    after the fact. Comparable by value for test assertions.
    """

    urgent: bool
    source: str  # one of the SOURCE_* sentinels
    reasoning: str = ""

    @property
    def from_llm(self) -> bool:
        return self.source == SOURCE_LLM

    @property
    def from_fallback(self) -> bool:
        return self.source == SOURCE_KEYWORD_FALLBACK


def resolve_classifier_config(skill_loader: Any) -> dict[str, Any]:
    """Load the classifier YAML from the channel-protocol skill. Falls
    back to `_FALLBACK_CONFIG` on any failure — broken/missing/malformed
    YAML never breaks the classifier path.
    """
    if skill_loader is None:
        return dict(_FALLBACK_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file(
            "channel-protocol", "urgency-classifier.yaml"
        )
    except Exception:
        log.debug("urgency-classifier.yaml load raised — using fallback", exc_info=True)
        return dict(_FALLBACK_CONFIG)
    if not isinstance(cfg, dict):
        return dict(_FALLBACK_CONFIG)
    # Merge over the fallback so a partial YAML still works (only the
    # declared keys override; missing keys keep fallback values).
    merged = dict(_FALLBACK_CONFIG)
    for k, v in cfg.items():
        if v is not None:
            merged[k] = v
    return merged


def _extract_json_object(text: str) -> dict[str, Any] | None:
    """Defensively pull a JSON object out of the LLM's response.

    The classifier prompt requests strict JSON-only output, but in
    practice models sometimes emit a code fence, a leading sentence,
    or trailing prose. We:
    1. Strip common code-fence wrappers.
    2. Find the first balanced `{...}` block and json.loads it.
    3. Return None on any failure — caller falls back to keywords.

    This is the load-bearing parser: the classifier's reliability
    depends on this being robust to typical malformed output without
    being SO permissive that it accepts wrong shapes.
    """
    if not text or not isinstance(text, str):
        return None
    stripped = text.strip()
    # Strip ```json ... ``` or ``` ... ``` fences if present
    if stripped.startswith("```"):
        # Drop first line (```json or ```) and trailing ```
        stripped = re.sub(r"^```[a-zA-Z]*\n?", "", stripped)
        stripped = re.sub(r"\n?```\s*$", "", stripped)
        stripped = stripped.strip()
    # Find first balanced JSON object via brace-walk (robust to
    # quoted braces inside strings).
    start = stripped.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(stripped)):
        ch = stripped[i]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blob = stripped[start : i + 1]
                try:
                    parsed = json.loads(blob)
                except json.JSONDecodeError:
                    return None
                if not isinstance(parsed, dict):
                    return None
                return parsed
    return None


def _coerce_urgent_bool(value: Any) -> bool | None:
    """Strict bool extraction from the classifier's JSON field. Accept
    real booleans, the strings "true"/"false" case-insensitively, and
    the integers 1/0. Reject everything else (returns None — caller
    falls back to keywords)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("true", "yes"):
            return True
        if v in ("false", "no"):
            return False
    return None


def _keyword_fallback(
    friend_text: str,
    vault_dir: Any,
    source_on_match: str = SOURCE_KEYWORD_FALLBACK,
) -> ClassifierResult:
    """Run the legacy `contains_any` substring match. Caller decides
    whether this is a fallback (LLM failed) or the primary signal
    (classifier disabled in YAML)."""
    try:
        keywords = load_keywords(
            "core/channel-protocol/config/urgency.yaml",
            vault_dir=vault_dir,
        )
        urgent = bool(contains_any(friend_text, keywords))
    except Exception:
        # If even the keyword loader fails, default to NOT forwarding.
        # Safer-by-default — never forward without a positive signal.
        log.debug("keyword fallback raised — defaulting to no-forward", exc_info=True)
        return ClassifierResult(
            urgent=False,
            source=SOURCE_DEFAULT_SAFE,
            reasoning="keyword fallback failed; default safe",
        )
    return ClassifierResult(
        urgent=urgent,
        source=source_on_match,
        reasoning="urgency keyword matched" if urgent else "no urgency keyword matched",
    )


async def classify_urgent_for_forward(
    llm: Any,
    *,
    sender: str,
    friend_text: str,
    agent_reply: str,
    config: dict[str, Any] | None = None,
    vault_dir: Any = None,
) -> ClassifierResult:
    """Classify whether a friend's message should be forwarded to the
    owner's self-chat. LLM is primary; keyword fallback covers every
    failure mode.

    Args:
        llm: an LLMProvider instance (`UniversalProvider`) with `.complete(...)`.
        sender: friend's identifier (number or handle) for the prompt.
        friend_text: the raw message the friend sent.
        agent_reply: the agent's planned reply to the friend (after the
            reply turn completes). Lets the classifier see whether the
            agent's promise (e.g. "I'll let Wolf know") aligns with the
            actual urgency of the message.
        config: optional pre-resolved classifier config dict. If None,
            uses `_FALLBACK_CONFIG`.
        vault_dir: passed to `load_keywords` for the fallback path so
            vault-local overrides of urgency.yaml are honoured.

    Returns:
        ClassifierResult — never raises. Worst case is the default-safe
        path (urgent=False, source=SOURCE_DEFAULT_SAFE).
    """
    if config is None:
        config = dict(_FALLBACK_CONFIG)

    # If classifier is disabled in YAML, use keyword path as primary.
    if not config.get("enabled", True):
        result = _keyword_fallback(friend_text, vault_dir)
        # Re-tag source as "disabled" so logs/tests can tell apart
        # "ran keyword as fallback after LLM failure" from "ran keyword
        # because classifier deliberately disabled".
        return ClassifierResult(
            urgent=result.urgent,
            source=SOURCE_DISABLED,
            reasoning=result.reasoning,
        )

    # If no LLM is wired, fall back to keywords (or default-safe per config).
    if llm is None:
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)

    # Build the classifier prompt. Use safe defaults for any None inputs
    # so the template substitution never blows up.
    safe_sender = sender or "unknown"
    safe_text = (friend_text or "").strip()
    safe_reply = (agent_reply or "").strip()
    if not safe_text:
        # Empty friend message — nothing to classify; not urgent.
        return ClassifierResult(
            urgent=False,
            source=SOURCE_LLM,
            reasoning="empty friend message",
        )

    template = config.get(
        "prompt_template", _FALLBACK_CONFIG["prompt_template"]
    )
    try:
        prompt = template.format(
            sender=safe_sender,
            friend_text=safe_text[:2000],  # bound prompt size
            agent_reply=safe_reply[:1500],
        )
    except (KeyError, IndexError, ValueError):
        log.debug("classifier prompt template format failed — using fallback")
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)

    # Resolve model for the requested tier. The agent path resolves
    # models via ModelRouter, but our llm reference here is the raw
    # provider — use its default model (selected at startup by tier).
    timeout = float(config.get("timeout_seconds", 8.0))
    max_tokens = int(config.get("max_tokens", 80))
    temperature = float(config.get("temperature", 0.1))

    # Fire the classifier call with a hard timeout. asyncio.wait_for
    # cancels if the model hangs; the cancel becomes a fallback.
    try:
        from agntspace.llm.base import Message

        messages = [Message(role="user", content=prompt)]
        response = await asyncio.wait_for(
            llm.complete(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            ),
            timeout=timeout,
        )
        raw = response.content if hasattr(response, "content") else str(response)
    except TimeoutError:
        log.info("urgent classifier timed out after %ss — falling back to keywords", timeout)
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)
    except Exception:
        log.debug("urgent classifier LLM call raised — falling back", exc_info=True)
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)

    parsed = _extract_json_object(raw)
    if parsed is None:
        log.info("urgent classifier returned non-JSON output — falling back to keywords")
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)

    urgent = _coerce_urgent_bool(parsed.get("urgent_forward"))
    if urgent is None:
        log.info("urgent classifier returned non-bool urgent_forward — falling back to keywords")
        return _attempt_keyword_fallback_or_safe(friend_text, vault_dir, config)

    reasoning = parsed.get("reasoning")
    if not isinstance(reasoning, str):
        reasoning = ""
    return ClassifierResult(
        urgent=urgent,
        source=SOURCE_LLM,
        reasoning=reasoning[:240],  # bound size
    )


def _attempt_keyword_fallback_or_safe(
    friend_text: str,
    vault_dir: Any,
    config: dict[str, Any],
) -> ClassifierResult:
    """Internal — when the LLM path failed, decide between keyword
    fallback and default-safe based on YAML config."""
    if config.get("fallback_to_keywords_on_failure", True):
        return _keyword_fallback(friend_text, vault_dir)
    return ClassifierResult(
        urgent=False,
        source=SOURCE_DEFAULT_SAFE,
        reasoning="classifier failed; fallback_to_keywords_on_failure is false",
    )


def disagreement(
    llm_result: ClassifierResult,
    friend_text: str,
    vault_dir: Any,
) -> dict[str, Any] | None:
    """Return a disagreement-summary dict when the LLM classifier and
    the keyword fallback would have given different answers. Used by
    the caller to emit a medium-importance activity event so the user
    can tune the YAMLs over time. Returns None when they agree OR when
    the LLM didn't run (no signal to compare against).

    Important: this is OFF the hot path — called only when the LLM
    succeeded and we want to spot-check against the keyword backstop.
    """
    if llm_result.source != SOURCE_LLM:
        return None
    try:
        kw_result = _keyword_fallback(friend_text, vault_dir)
    except Exception:
        return None
    if kw_result.urgent == llm_result.urgent:
        return None
    return {
        "llm_urgent": llm_result.urgent,
        "keyword_urgent": kw_result.urgent,
        "llm_reasoning": llm_result.reasoning,
        "preview": (friend_text or "")[:240],
    }
