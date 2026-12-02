"""Career item → job relevance scoring via the LLM (semantic, not keyword).

Replaces the brittle keyword-overlap heuristic in
``CareerService.suggest_items_for_application`` with a real semantic
relevance pass: one LLM call reads the job description + the candidate's
items and returns a 0-100 relevance score + a one-line reason per item.

Why this exists: the lexical scorer (counts JD words literally present in
an item's tags/body) cannot see semantic relevance — a highly relevant
role that doesn't share surface vocabulary with the JD scored near-zero,
which read to the user as "these items are irrelevant" when they weren't.

Engine: this module. Strategy (model, tier, budget, prompt) lives in
``defaults/skills/_meta/career-relevance-score/config/score.yaml`` (Rule
12). Missing/malformed YAML falls back to ``_FALLBACK_CONFIG`` (tagged
# arch:deterministic).

Contract: ``score_items_via_llm`` NEVER raises. On any failure (kill
switch, no agent, empty JD, malformed LLM output) it returns ``{}`` and
the caller keeps the keyword scores.
"""
from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agntspace.agent.agent import Agent
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)


_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback when YAML missing/broken
    "enabled": True,
    # Semantic relevance judgement needs a capable model minimum — on
    # LOCAL mode `reasoning` maps to your largest Ollama model.
    "llm_tier": "reasoning",
    # Exact model override (wins over tier). Empty = use the tier table.
    "llm_model": "",
    "llm_max_tokens": 4000,
    "llm_timeout_seconds": 240,
    # Bound the JD + per-item snippet so the prompt stays sane.
    "max_jd_chars": 16000,
    "max_item_snippet_chars": 600,
    # Hard cap on how many items go into one scoring call.
    "max_items": 80,
    "prompt_template": (
        "You are a senior recruiter scoring how relevant each of a "
        "candidate's CV items is to a SPECIFIC job. Judge SEMANTIC "
        "relevance, not keyword overlap — a role described in different "
        "words can still be highly relevant.\n\n"
        "For EACH item, return a relevance score 0-100 and a SHORT reason "
        "(max ~12 words) explaining the score in terms of THIS job:\n"
        "  90-100: directly on-target — core to this role.\n"
        "  60-89:  strongly relevant — transferable strengths.\n"
        "  30-59:  somewhat relevant — partial / adjacent.\n"
        "  0-29:   weakly relevant — include only if space allows.\n\n"
        "Output JSON ONLY (no preamble, no markdown fences). A single "
        "object mapping each item's KEY to {{\"score\": <int>, \"reason\": "
        "<string>}}. Use the EXACT keys given. Score EVERY item.\n\n"
        "JOB DESCRIPTION:\n{jd_text}\n\n"
        "CANDIDATE ITEMS (key — title — snippet):\n{items_block}"
    ),
}


def resolve_config(skill_loader: SkillLoader | None) -> dict[str, Any]:
    """Load the ``career-relevance-score`` YAML config; deterministic fallback."""
    if skill_loader is None:
        return dict(_FALLBACK_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file("career-relevance-score", "score.yaml")
    except Exception:  # noqa: BLE001
        log.debug("career-relevance: YAML load failed, using fallback", exc_info=True)
        return dict(_FALLBACK_CONFIG)
    if not isinstance(cfg, dict) or not cfg:
        return dict(_FALLBACK_CONFIG)
    merged = dict(_FALLBACK_CONFIG)
    merged.update(cfg)
    return merged


def _parse_scores_json(raw: str) -> dict[str, Any] | None:
    """Tolerant parse of a single top-level JSON object from LLM output.

    Strips ```json fences and reasoning ``<think>`` blocks, then brace-walks
    to the first balanced ``{...}`` span. Returns None if no object found.
    """
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    # Drop reasoning-model think blocks.
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    # Strip code fences.
    if "```" in text:
        m = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
        if m:
            text = m.group(1).strip()
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                span = text[start : i + 1]
                try:
                    obj = json.loads(span)
                    return obj if isinstance(obj, dict) else None
                except (ValueError, TypeError):
                    return None
    return None


def _coerce_score(value: Any) -> int | None:
    """Coerce an LLM score to an int in [0, 100], or None if unusable."""
    try:
        n = int(round(float(value)))
    except (TypeError, ValueError):
        return None
    return max(0, min(100, n))


def build_items_block(items: list[dict[str, Any]], *, max_snippet_chars: int) -> str:
    """Render the items list for the prompt: ``key — title — snippet``.

    ``items`` entries are the shape produced by
    ``ItemsService.all_items_for_suggestion`` (category/slug/title +
    ``body_lower``). The key is ``category/slug`` — the LLM must echo it.
    """
    lines: list[str] = []
    for it in items:
        key = f"{it.get('category', '')}/{it.get('slug', '')}"
        title = str(it.get("title", "") or it.get("slug", "")).strip()
        # Prefer a readable snippet from the (lowercased) body; collapse ws.
        body = str(it.get("body_lower", "") or "")
        snippet = re.sub(r"\s+", " ", body).strip()[:max_snippet_chars]
        lines.append(f"- {key} — {title} — {snippet}")
    return "\n".join(lines)


async def score_items_via_llm(
    *,
    jd_text: str,
    items: list[dict[str, Any]],
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Score each item's relevance to the JD. Returns ``{key: {score, reason}}``.

    Returns ``{}`` on any failure (kill switch, no agent, empty JD/items,
    malformed output). Never raises — the caller falls back to the keyword
    scores.
    """
    config = cfg if cfg is not None else resolve_config(skill_loader)
    if not config.get("enabled", True):
        return {}
    if agent is None:
        return {}
    if not isinstance(jd_text, str) or not jd_text.strip():
        return {}
    if not items:
        return {}

    max_items = int(config.get("max_items", 80))
    items = items[:max_items]

    max_jd = int(config.get("max_jd_chars", 16_000))
    jd = jd_text.strip()
    if len(jd) > max_jd:
        jd = jd[:max_jd] + "\n\n[... JD truncated ...]"

    snippet_cap = int(config.get("max_item_snippet_chars", 600))
    items_block = build_items_block(items, max_snippet_chars=snippet_cap)

    template = str(config.get("prompt_template", _FALLBACK_CONFIG["prompt_template"]))
    try:
        prompt = template.format(jd_text=jd, items_block=items_block)
    except (KeyError, ValueError):
        prompt = _FALLBACK_CONFIG["prompt_template"].format(jd_text=jd, items_block=items_block)

    tier = str(config.get("llm_tier", "reasoning"))
    model_override = str(config.get("llm_model", "") or "").strip() or None
    try:
        max_tokens = int(config.get("llm_max_tokens", 4000))
    except (TypeError, ValueError):
        max_tokens = 4000

    try:
        result = await agent.process_task(
            prompt, model_tier=tier, model=model_override, max_tokens=max_tokens,
        )
    except Exception:  # noqa: BLE001
        log.debug("career-relevance: LLM call failed", exc_info=True)
        return {}
    if not isinstance(result, str) or not result.strip():
        return {}

    parsed = _parse_scores_json(result)
    if not isinstance(parsed, dict):
        log.debug("career-relevance: output not parseable: %r", result[:200])
        return {}

    # Only keep keys the LLM was actually given (defend against hallucinated keys).
    valid_keys = {f"{it.get('category', '')}/{it.get('slug', '')}" for it in items}
    out: dict[str, dict[str, Any]] = {}
    for key, val in parsed.items():
        if key not in valid_keys or not isinstance(val, dict):
            continue
        score = _coerce_score(val.get("score"))
        if score is None:
            continue
        reason = str(val.get("reason", "")).strip()[:160]
        out[str(key)] = {"score": score, "reason": reason}
    return out


__all__ = [
    "build_items_block",
    "resolve_config",
    "score_items_via_llm",
]
