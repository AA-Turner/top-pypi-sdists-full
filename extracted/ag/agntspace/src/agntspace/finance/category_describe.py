"""Draft a category description with the LLM — the "Suggest" affordance.

A category cannot be saved without a description, and that description is a
working instruction rather than a label: ``SuggestionEngine`` Layer B feeds
it to the classifier on every receipt line. A vague one misroutes spend
silently, for years. Writing a good one from a blank textarea is real work,
so the agent drafts it and the user edits before saving.

**The draft is grounded in the LIVE taxonomy, and that is the whole design.**
The prompt carries the user's own slugs and a sample of their own
descriptions, which means the draft inherits, for free:

- the **language** (a vault whose descriptions are Swedish gets Swedish back
  — nothing detects or translates anything, Rule 11);
- the **house style** (the shipped taxonomy's "Excludes X (→ ``slug``)"
  border-drawing convention);
- the **borders** (it can only cross-reference buckets that exist, so a
  reference is never fabricated — Rule 16).

Strategy — the prompt, the exemplar count, the length target, the model
knobs — lives in ``transaction-categorize/config/describe.yaml`` (Rule 12).
This module is the engine: it composes the prompt, calls the provider once,
validates the reply, and refuses to guess when anything is missing.

Nothing here writes. The suggestion is returned to the caller and reaches
the taxonomy only through the ordinary create/update path, when the user
presses Add/Save.

Shared by ``POST /api/finance/categories/suggest-description`` and (over
that route) the ``finance-category-suggest`` CLI command, so the two can
never draft differently.

Errors: :class:`CategoryDescribeError` with a stable ``code`` — callers map
it to their own transport (the route to an HTTP status + an honest,
actionable message; Rule 26).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agntspace.llm.base import LLMProvider
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)

SKILL_NAME = "transaction-categorize"
CONFIG_FILENAME = "describe.yaml"
CONFIG_BLOCK = "suggest_description"


class CategoryDescribeError(Exception):
    """A suggestion could not be produced. ``code`` is the stable machine
    identifier callers branch on; ``args[0]`` is the human sentence."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


# ────────────────────────────────────────────────────────────────────
# Config
# ────────────────────────────────────────────────────────────────────
# Engine fallback for the drafting prompt. Deliberately a near-copy of the
# shipped describe.yaml: this is the safety net for a half-wired install
# (skill loader down, YAML unreadable), NOT the place to tune behaviour —
# edit the YAML, which wins whenever it loads. Same relationship as
# suggestions.py's _LLM_CATEGORIZE_FALLBACK to its skill block.
_FALLBACK_PROMPT = (  # arch:deterministic — degraded-mode mirror of describe.yaml's system_prompt
    "You draft one description for a personal-finance expense category, for "
    "a taxonomy the user already owns.\n\n"
    "That description is a working instruction, not a label: an automatic "
    "classifier reads it to decide which receipt lines land in this bucket. "
    "Write it the way you would brief a new bookkeeper on their first day.\n\n"
    "LANGUAGE: write in the SAME LANGUAGE as the example descriptions you "
    "are shown. Do not translate them, and do not switch to English. If no "
    "examples are given, use the language named in the request.\n\n"
    "Name the concrete things that belong here, draw the borders against the "
    "neighbouring buckets that would otherwise steal these lines (naming them "
    "in backticks), and stay one short paragraph of roughly {max_words} "
    "words. Cross-reference ONLY slugs from the taxonomy list you are given; "
    "never invent one. Never invent facts about the user or their merchants.\n\n"
    "Return ONLY a JSON object, no prose and no code fence:\n"
    '{"description": "<one paragraph>", "typical_merchants": ["<merchant or merchant class>", ...]}'
)


# Text meaning "nobody has written this yet". The vault YAML wins; this
# mirrors it for a half-wired install. Keep in sync with describe.yaml's
# placeholder_markers, whose first two entries match the stand-in
# category-orphan-detect generates on adoption.
_FALLBACK_PLACEHOLDERS: tuple[str, ...] = (  # arch:deterministic — degraded-mode mirror of describe.yaml placeholder_markers
    "Refine this description",
    "Historical ledger category",
    "Auto-detected from",
    "TODO",
)


@dataclass(frozen=True)
class DescribeConfig:
    """Resolved knobs for one drafting call."""

    system_prompt: str = _FALLBACK_PROMPT
    few_shot: int = 6
    max_words: int = 45
    suggest_merchants: bool = True
    max_merchants: int = 5
    max_tokens: int = 500
    temperature: float = 0.3
    timeout_seconds: float = 45.0
    placeholder_markers: tuple[str, ...] = _FALLBACK_PLACEHOLDERS


def _as_int(raw: object, default: int, *, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(raw)))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _as_float(raw: object, default: float, *, low: float, high: float) -> float:
    try:
        return max(low, min(high, float(raw)))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def load_config(skills: SkillLoader | None) -> DescribeConfig:
    """Read ``describe.yaml``'s ``suggest_description`` block.

    Falls back field-by-field, so a YAML that sets only ``few_shot`` keeps
    the shipped prompt. A missing/unreadable file yields all defaults — the
    feature degrades to the engine mirror rather than going dark.

    ``describe.yaml`` is a config file NEXT TO SKILL.md, not a frontmatter
    block, so this reads through ``load_skill_config_file``. (The sibling
    trap is documented in ``suggestions.py._load_taxonomy``: reaching for
    ``get_skill_config`` there returned an empty dict for weeks and silently
    disabled Layer B.)
    """
    if skills is None:
        return DescribeConfig()
    try:
        raw = skills.load_skill_config_file(SKILL_NAME, CONFIG_FILENAME)
    except Exception:
        log.debug("describe.yaml unreadable — using engine defaults", exc_info=True)
        return DescribeConfig()
    if not isinstance(raw, dict):
        return DescribeConfig()
    block = raw.get(CONFIG_BLOCK)
    if not isinstance(block, dict):
        return DescribeConfig()

    prompt = block.get("system_prompt")
    return DescribeConfig(
        system_prompt=(
            prompt.strip() if isinstance(prompt, str) and prompt.strip()
            else _FALLBACK_PROMPT
        ),
        few_shot=_as_int(block.get("few_shot"), 6, low=0, high=40),
        max_words=_as_int(block.get("max_words"), 45, low=10, high=200),
        suggest_merchants=block.get("suggest_merchants", True) is not False,
        max_merchants=_as_int(block.get("max_merchants"), 5, low=0, high=20),
        max_tokens=_as_int(block.get("max_tokens"), 500, low=100, high=4000),
        temperature=_as_float(block.get("temperature"), 0.3, low=0.0, high=1.0),
        timeout_seconds=_as_float(
            block.get("timeout_seconds"), 45.0, low=5.0, high=180.0,
        ),
        placeholder_markers=_as_markers(block.get("placeholder_markers")),
    )


def _as_markers(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list):
        return _FALLBACK_PLACEHOLDERS
    markers = tuple(str(m).strip() for m in raw if str(m).strip())
    # An explicitly empty list is a deliberate "flag nothing"; a malformed
    # one falls back rather than silently disabling detection.
    return markers if markers or raw == [] else _FALLBACK_PLACEHOLDERS


def is_placeholder_description(
    description: str, markers: tuple[str, ...] | None = None,
) -> bool:
    """Is this a generated stand-in rather than a real description?

    Empty counts. So does the text the orphan-adoption path writes, which
    literally asks the user to refine it — a category still carrying one is
    feeding noise to the classifier on every receipt line, silently, now
    that the classifier actually reads this field.
    """
    text = (description or "").strip()
    if not text:
        return True
    lowered = text.casefold()
    for marker in markers if markers is not None else _FALLBACK_PLACEHOLDERS:
        if marker.casefold() in lowered:
            return True
    return False


# ────────────────────────────────────────────────────────────────────
# Prompt building — pure, so the grounding is testable without a provider
# ────────────────────────────────────────────────────────────────────
def _slug_tokens(slug: str) -> set[str]:
    return {t for t in re.split(r"[-_\s]+", slug.lower()) if len(t) >= 3}


def pick_exemplars(
    categories: list[dict], *, target_slug: str, limit: int,
) -> list[dict]:
    """Choose which existing descriptions to show as style + language
    exemplars.

    Ranked by shared slug tokens with the new category, then by taxonomy
    order — siblings teach the borders best (``home-improvement`` next to
    ``garden``), and taxonomy order is stable, so the same taxonomy always
    yields the same prompt. ``other`` sorts last: it is the structural
    review sink and its description teaches nothing about drawing borders.
    """
    if limit <= 0:
        return []
    target = _slug_tokens(target_slug)
    scored: list[tuple[int, int, int, dict]] = []
    for order, cat in enumerate(categories):
        slug = str(cat.get("slug") or "").strip()
        desc = str(cat.get("description") or "").strip()
        if not slug or not desc or slug == target_slug:
            continue
        overlap = len(target & _slug_tokens(slug))
        scored.append((0 if slug != "other" else 1, -overlap, order, cat))
    scored.sort(key=lambda row: row[:3])
    return [row[3] for row in scored[:limit]]


def build_messages(
    *,
    slug: str,
    categories: list[dict],
    config: DescribeConfig,
    hint: str = "",
    typical_merchants: list[str] | None = None,
    language: str = "",
) -> tuple[str, str]:
    """Compose ``(system, user)`` for one drafting call.

    The system half is the skill's prompt with ``{max_words}`` filled in.
    The user half is the grounding: every existing slug (so a
    cross-reference can only name a real bucket), the chosen exemplars (so
    language and style come from the vault, not from a default), whatever
    the user already typed, and the slug to describe.

    Token REPLACE, not ``str.format``: the prompt ends with a literal JSON
    example, so ``.format`` raises on its braces — and the raise is silent
    (a caught KeyError leaves a literal ``{max_words}`` in the model's
    instructions and nothing reports it). Replacement also spares whoever
    edits describe.yaml from knowing Python's brace-escaping rules, which
    is the point of strategy living in YAML.
    """
    system = config.system_prompt.replace("{max_words}", str(config.max_words))

    known = [
        str(c.get("slug") or "").strip()
        for c in categories
        if str(c.get("slug") or "").strip() and str(c.get("slug") or "").strip() != slug
    ]
    exemplars = pick_exemplars(
        categories, target_slug=slug, limit=config.few_shot,
    )
    typed = [m.strip() for m in (typical_merchants or []) if m.strip()]

    parts: list[str] = []
    if known:
        parts.append(
            "The user's existing categories (cross-reference ONLY these):\n"
            + ", ".join(known),
        )
    if exemplars:
        parts.append(
            "Examples from this same taxonomy — match their LANGUAGE, their "
            "level of detail, and the way they draw borders:\n"
            + "\n".join(
                f"- {e['slug']}: {e['description']}" for e in exemplars
            ),
        )
    else:
        # First category in an empty taxonomy: nothing to imitate, so the
        # locale is the only language signal there is. Named, never guessed
        # from the slug's spelling.
        parts.append(
            "This taxonomy has no descriptions yet, so there is nothing to "
            "imitate. Write in "
            + (f"the user's language ({language})" if language else "English")
            + ", in a plain briefing tone.",
        )
    if typed:
        parts.append(
            "The user already listed these merchants for it, so cover them "
            "and do NOT return typical_merchants:\n" + ", ".join(typed),
        )
    elif not config.suggest_merchants:
        parts.append("Do NOT return typical_merchants.")
    if hint.strip():
        parts.append(f"The user's note about what belongs here:\n{hint.strip()}")

    parts.append(
        f"Write the description for the new category: {slug}\n\n"
        "Return ONLY the JSON object.",
    )
    return system, "\n\n".join(parts)


# ────────────────────────────────────────────────────────────────────
# Reply parsing — pure
# ────────────────────────────────────────────────────────────────────
def parse_reply(
    text: str, *, max_merchants: int, allow_merchants: bool = True,
) -> dict:
    """Parse ``{"description": ..., "typical_merchants": [...]}``.

    Tolerant of a code fence and of prose around the object (the same
    shapes ``suggestions._parse_index_to_slug_json`` handles). A reply the
    model truncated mid-object fails to parse here, which is the point:
    an unparseable JSON object is the honest signal that the answer is
    incomplete, so the caller reports a failure instead of saving half a
    sentence.

    Raises :class:`CategoryDescribeError` — never returns a partial draft.
    """
    if not text or not text.strip():
        raise CategoryDescribeError("empty_reply", "The model returned nothing.")
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise CategoryDescribeError(
            "unparseable_reply",
            "The model's reply was not the JSON object this step expects.",
        )
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise CategoryDescribeError(
            "unparseable_reply",
            "The model's reply was cut off or malformed JSON.",
        ) from exc
    if not isinstance(parsed, dict):
        raise CategoryDescribeError(
            "unparseable_reply", "The model returned JSON that is not an object.",
        )

    description = parsed.get("description")
    if not isinstance(description, str) or not description.strip():
        raise CategoryDescribeError(
            "empty_description", "The model returned no description text.",
        )

    merchants: list[str] = []
    if allow_merchants and max_merchants > 0:
        raw = parsed.get("typical_merchants")
        if isinstance(raw, list):
            seen: set[str] = set()
            for entry in raw:
                if not isinstance(entry, str):
                    continue
                value = entry.strip()
                key = value.lower()
                if not value or key in seen:
                    continue
                seen.add(key)
                merchants.append(value)
                if len(merchants) >= max_merchants:
                    break

    return {
        "description": " ".join(description.split()),
        "typical_merchants": merchants,
    }


def unknown_references(description: str, known_slugs: set[str]) -> list[str]:
    """Backticked slugs in the draft that are not in the taxonomy.

    Observability only: the fix for a fabricated cross-reference is the
    grounding in the prompt (Rule 15 — fix the source, don't regex the
    output), so this reports rather than edits. A non-empty result on a
    real vault means the grounding regressed.
    """
    refs = {m.lower() for m in re.findall(r"`([a-z0-9][a-z0-9\-]*)`", description.lower())}
    return sorted(refs - {s.lower() for s in known_slugs})


# ────────────────────────────────────────────────────────────────────
# The call
# ────────────────────────────────────────────────────────────────────
async def suggest_description(
    *,
    llm: LLMProvider | None,
    skills: SkillLoader | None,
    slug: str,
    categories: list[dict],
    hint: str = "",
    typical_merchants: list[str] | None = None,
    language: str = "",
    model: str | None = None,
    model_router=None,
) -> dict:
    """Draft a description (and, when the user typed none, merchants).

    Returns ``{"slug", "description", "typical_merchants", "model",
    "grounded_in"}`` — ``grounded_in`` is the number of exemplars that
    actually shaped the draft, so the caller can say *why* it sounds like
    the rest of the taxonomy instead of asserting it (Rule 20: report what
    was measured).

    Raises :class:`CategoryDescribeError` on every failure path. **No
    silent fallback**: this refuses rather than returning a generic
    English gloss, because a plausible wrong description is worse than an
    empty textarea — the user would save it, and the classifier would
    quietly route spend by it for years.

    On the "never fail silently" law (CLAUDE.md Development Notes): this is
    an interactive request the user is waiting on, so the failure is
    *surfaced*, not queued — the retry is the user pressing the button
    again, on a draft nothing has persisted yet. Queueing would produce a
    suggestion for a modal that closed minutes ago.
    """
    clean_slug = (slug or "").strip().lower()
    if not clean_slug:
        raise CategoryDescribeError(
            "no_slug", "Type the slug first — it is what gets described.",
        )
    if llm is None:
        raise CategoryDescribeError(
            "llm_unavailable",
            "No language model is connected, so nothing can draft this.",
        )

    config = load_config(skills)
    typed = [m.strip() for m in (typical_merchants or []) if m.strip()]
    system, user = build_messages(
        slug=clean_slug,
        categories=categories,
        config=config,
        hint=hint,
        typical_merchants=typed,
        language=language,
    )

    from agntspace.llm.base import Message

    # Honour the `finance-categorize` model slot — the same slot the
    # classifier that will READ this description runs on (free-model
    # routing, post-wired in main.py). Explicit model wins; None falls
    # through to the provider default.
    slot_model = None
    if model_router is not None:
        try:
            slot_model = model_router.assigned_model_for(slot="finance-categorize")
        except Exception:
            log.debug("model slot lookup failed — using provider default", exc_info=True)
    chosen = (model or "").strip() or slot_model or None

    try:
        resp = await asyncio.wait_for(
            llm.complete(
                messages=[Message(role="user", content=user)],
                system=system,
                max_tokens=config.max_tokens,
                temperature=config.temperature,
                model=chosen,
            ),
            timeout=config.timeout_seconds,
        )
    except TimeoutError as exc:
        raise CategoryDescribeError(
            "timeout",
            f"The model did not answer within {int(config.timeout_seconds)}s.",
        ) from exc
    except CategoryDescribeError:
        raise
    except Exception as exc:
        log.warning("category description draft failed for %r", clean_slug, exc_info=True)
        raise CategoryDescribeError(
            "llm_failed", f"The model call failed: {exc}",
        ) from exc

    result = parse_reply(
        resp.content if resp else "",
        max_merchants=config.max_merchants,
        allow_merchants=config.suggest_merchants and not typed,
    )

    known = {
        str(c.get("slug") or "").strip()
        for c in categories
        if str(c.get("slug") or "").strip()
    }
    strays = unknown_references(result["description"], known)
    if strays:
        # Left in the text on purpose: it is the user's draft to edit, and
        # silently rewriting their sentence is the band-aid Rule 15 forbids.
        # A real occurrence means the grounding above stopped working.
        log.warning(
            "drafted description for %r cross-references unknown slugs: %s",
            clean_slug, ", ".join(strays),
        )

    return {
        "slug": clean_slug,
        "description": result["description"],
        "typical_merchants": result["typical_merchants"],
        "model": getattr(resp, "model", "") or chosen or "",
        "grounded_in": len(
            pick_exemplars(categories, target_slug=clean_slug, limit=config.few_shot),
        ),
    }


__all__ = [
    "CategoryDescribeError",
    "DescribeConfig",
    "build_messages",
    "is_placeholder_description",
    "load_config",
    "parse_reply",
    "pick_exemplars",
    "suggest_description",
    "unknown_references",
]
