"""Career listing screener — "is this job worth my time?" (2026-08-16).

The career coach's first judgement on a listing: ONE LLM call reads the
candidate's profile (their career items) and the listing's verbatim JD and
returns a fit score, a verdict band, what matches, what is missing and a
one-sentence summary. Listing-scoped — it runs BEFORE an application exists,
which is what makes it a screener rather than the application-scoped gap
analysis / relevance scoring the applications page already has.

Runs on demand (``POST /api/career/listings/{slug}/screen``, the ``Screen``
button, the ``screen_career_listing`` agent tool, ``agntspace career screen``)
and continuously (``CareerScreenerRunner`` on the heartbeat screens listings
that have never been screened; the enrichment job chains a screen after it
fills the structured fields).

Engine (this module) vs strategy (Rule 12): every threshold, the verdict
bands, the prompt, the tier/model, the cadence and the per-cycle cap live in
``defaults/skills/_meta/career-screener/config/screen.yaml``. The engine is
a pure function over rows + config with a deterministic ``_FALLBACK_CONFIG``.

Rule 27 — the verdict is a SUGGESTION, so correcting it must change the next
one. The user can override a verdict (``PATCH .../screen-verdict``); the
override is stored with ``screen_verdict_source="user_override"`` (a
correction, distinguishable from an agent stamp — Rule 27a) and
``collect_verdict_corrections`` reads those back into the prompt as
calibration examples ("the user rated X at Y as weak: '<note>'"), so the
model sees the user's actual bar. Only USER verdicts are read back — the
engine never trains on its own output (Rule 27d).

Contract: ``screen_via_llm`` NEVER raises. Failure returns ``None`` and the
caller records ``screen_status="failed"`` + the reason (never a silent
skip — the "never fail silently" law).
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agntspace.agent.agent import Agent
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)

SKILL_NAME = "career-screener"
CONFIG_FILE = "screen.yaml"

# Verdict bands — a CLOSED enum (structural: the UI, the filter and the
# override PATCH all speak it). Where a score lands in them is YAML.
VERDICTS: tuple[str, ...] = ("strong", "possible", "weak")  # arch:deterministic — closed verdict enum; thresholds are YAML

# Provenance values for ``screen_verdict_source`` (Rule 27a — a correction
# is distinguishable from an agent stamp).
SOURCE_AGENT = "agent"
SOURCE_USER_OVERRIDE = "user_override"
USER_CORRECTION_SOURCES: frozenset[str] = frozenset({SOURCE_USER_OVERRIDE})

_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — engine fallback when YAML missing/broken
    "enabled": True,
    # A fit judgement across a whole profile is the semantic-judgement class
    # that needs a capable model minimum (the 2026-06-01 career lesson —
    # `capable` collapsed to a 14B in local mode and dropped items).
    "llm_tier": "reasoning",
    "llm_model": "",
    "llm_max_tokens": 4000,
    "llm_timeout_seconds": 240,
    # Prompt bounds.
    "max_jd_chars": 20_000,
    "max_profile_chars": 14_000,
    "max_item_snippet_chars": 400,
    "max_items": 120,
    "max_correction_examples": 8,
    "max_user_notes_chars": 2000,
    # Verdict bands (score >= threshold). Anything below `possible_min` is
    # `weak`.
    "strong_min": 75,
    "possible_min": 45,
    # Continuous screening (CareerScreenerRunner).
    "auto_screen": True,
    "cadence_minutes": 60,
    "max_per_cycle": 5,
    # Only listings still in the pipeline get screened automatically —
    # a rejected / withdrawn one is history.
    "auto_screen_statuses": ["saved"],
    "prompt_template": (
        "You are the candidate's career coach. Screen ONE job listing against "
        "the candidate's actual profile and decide whether it is worth their "
        "time. Judge SEMANTIC fit, not keyword overlap — a requirement met "
        "under a different name still counts, and a hard requirement the "
        "profile shows nothing for is a real gap.\n\n"
        "Return JSON ONLY (no preamble, no fences), one object:\n"
        '  "fit_score":  integer 0-100 — overall fit of THIS candidate to THIS job\n'
        '  "summary":    one sentence a busy person reads first (max ~25 words)\n'
        '  "strengths":  list of short strings — what in the profile matches (max 6)\n'
        '  "gaps":       list of short strings — hard requirements the profile does NOT show (max 6)\n'
        '  "seniority":  "under" | "match" | "over" — the role\'s level vs the candidate\n\n'
        "Scoring guide:\n"
        "  75-100: strong — apply; core requirements met, gaps minor.\n"
        "  45-74:  possible — worth a look; real gaps or a level mismatch.\n"
        "  0-44:   weak — not this one; a must-have is missing or the field is wrong.\n\n"
        "RULES: use only what the profile and the listing literally contain. "
        "Never invent experience the profile does not show. Empty lists are "
        "fine. If the listing text is not a job posting, fit_score 0 and say so "
        "in summary.\n"
        "{corrections_block}"
        "{user_notes_part}"
        "\nLISTING ({company} — {role}{location_part}):\n{jd_text}\n\n"
        "CANDIDATE PROFILE ({item_count} items):\n{profile}"
    ),
    "corrections_header": (
        "\nCALIBRATION — the candidate corrected earlier verdicts; match THEIR "
        "bar, not a generic one:\n"
    ),
    # Rendered into {user_notes_part} ONLY when the listing carries the
    # candidate's own notes (the dated timeline, newest first) — what THEY
    # flagged as important: must-haves, red flags, salary intel. The coach
    # weighs these, it does not parrot them.
    "user_notes_header": (
        "\nTHE CANDIDATE'S OWN NOTES ON THIS LISTING — what they flagged "
        "(must-haves, red flags, questions). Weigh these in the verdict:\n"
    ),
}


# ── Config ─────────────────────────────────────────────────────────────────

def resolve_config(skill_loader: SkillLoader | None) -> dict[str, Any]:
    """Load ``career-screener/config/screen.yaml`` merged over the fallback."""
    if skill_loader is None:
        return dict(_FALLBACK_CONFIG)
    try:
        cfg = skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE)
    except Exception:  # noqa: BLE001
        log.debug("career-screener: YAML load failed, using fallback", exc_info=True)
        return dict(_FALLBACK_CONFIG)
    if not isinstance(cfg, dict) or not cfg:
        return dict(_FALLBACK_CONFIG)
    merged = dict(_FALLBACK_CONFIG)
    merged.update(cfg)
    return merged


def _int(cfg: dict[str, Any], key: str, default: int) -> int:
    try:
        return int(cfg.get(key, default))
    except (TypeError, ValueError):
        return default


def verdict_from_score(score: int, cfg: dict[str, Any] | None = None) -> str:
    """Map a 0-100 score to a verdict band using the YAML thresholds."""
    config = cfg if cfg is not None else _FALLBACK_CONFIG
    strong_min = _int(config, "strong_min", 75)
    possible_min = _int(config, "possible_min", 45)
    if score >= strong_min:
        return "strong"
    if score >= possible_min:
        return "possible"
    return "weak"


# ── Result ─────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ScreenVerdict:
    """One screening result. ``verdict`` is derived from ``fit_score`` via
    the YAML bands — the model supplies the score, the config the band."""

    fit_score: int
    verdict: str
    summary: str = ""
    strengths: list[str] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    seniority: str = ""
    model: str = ""

    def to_listing_fields(self) -> dict[str, Any]:
        """The frontmatter patch ``CareerService.update_listing`` accepts."""
        return {
            "screen_status": "screened",
            "screen_score": int(self.fit_score),
            "screen_verdict": self.verdict,
            "screen_summary": self.summary,
            "screen_strengths": list(self.strengths),
            "screen_gaps": list(self.gaps),
            "screen_seniority": self.seniority,
            "screen_model": self.model,
            "screened_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "screen_error": "",
            "screen_verdict_source": SOURCE_AGENT,
        }


# ── Profile rendering ──────────────────────────────────────────────────────

def build_profile_text(
    items: list[dict[str, Any]],
    *,
    max_items: int = 120,
    max_snippet_chars: int = 400,
    max_profile_chars: int = 14_000,
) -> str:
    """Render career items (``all_items_for_suggestion`` shape) as a compact
    profile block. Deterministic order: display_order desc, then category,
    then title, so the same profile renders the same prompt."""
    rows = sorted(
        (it for it in items if isinstance(it, dict)),
        key=lambda it: (
            -int(it.get("display_order", 100) or 100),
            str(it.get("category", "")),
            str(it.get("title", "")).lower(),
        ),
    )[:max_items]
    lines: list[str] = []
    total = 0
    for it in rows:
        cat = str(it.get("category", "") or "")
        title = str(it.get("title", "") or it.get("slug", "")).strip()
        tags = [str(t) for t in (it.get("tags") or []) if str(t).strip()]
        body = str(it.get("body_lower", "") or it.get("body", "") or "")
        snippet = re.sub(r"\s+", " ", body).strip()[:max_snippet_chars]
        parts = [f"- [{cat}] {title}"]
        if tags:
            parts.append("tags: " + ", ".join(tags[:12]))
        if snippet:
            parts.append(snippet)
        line = " — ".join(parts)
        if total + len(line) + 1 > max_profile_chars:
            lines.append(f"- [... {len(rows) - len(lines)} more items omitted for length ...]")
            break
        lines.append(line)
        total += len(line) + 1
    return "\n".join(lines)


# ── Rule 27 — read the user's corrections back ─────────────────────────────

def collect_verdict_corrections(
    listings: list[dict[str, Any]], *, limit: int = 8,
) -> list[dict[str, str]]:
    """Every listing where the USER overrode the verdict, newest first.

    Reads ``screen_verdict_source`` and keeps only rows whose source is in
    ``USER_CORRECTION_SOURCES`` — an agent stamp is never a calibration
    example (Rule 27d). ``listings`` are ``list_listings`` item dicts.
    """
    out: list[dict[str, str]] = []
    for row in listings:
        if not isinstance(row, dict):
            continue
        if str(row.get("screen_verdict_source", "") or "") not in USER_CORRECTION_SOURCES:
            continue
        user_verdict = str(row.get("screen_user_verdict", "") or "").strip()
        if user_verdict not in VERDICTS:
            continue
        out.append({
            "company": str(row.get("company", "") or ""),
            "role": str(row.get("role", "") or ""),
            "agent_verdict": str(row.get("screen_verdict", "") or ""),
            "agent_score": str(row.get("screen_score", "") or ""),
            "user_verdict": user_verdict,
            "note": str(row.get("screen_user_note", "") or "").strip(),
            "at": str(row.get("screen_user_verdict_at", "") or ""),
        })
    out.sort(key=lambda r: r["at"], reverse=True)
    return out[: max(0, int(limit))]


def render_corrections_block(corrections: list[dict[str, str]], cfg: dict[str, Any]) -> str:
    if not corrections:
        return ""
    header = str(cfg.get("corrections_header", _FALLBACK_CONFIG["corrections_header"]))
    lines = []
    for c in corrections:
        was = f"coach said {c['agent_verdict']}" + (f" ({c['agent_score']})" if c["agent_score"] else "")
        line = f"- {c['company']} — {c['role']}: {was}; the candidate said {c['user_verdict'].upper()}"
        if c["note"]:
            line += f' — "{c["note"][:200]}"'
        lines.append(line)
    return header + "\n".join(lines) + "\n"


# ── Prompt + parse ─────────────────────────────────────────────────────────

def build_screen_prompt(
    *,
    cfg: dict[str, Any],
    profile: str,
    item_count: int,
    jd_text: str,
    company: str,
    role: str,
    location: str = "",
    corrections: list[dict[str, str]] | None = None,
    user_notes: str = "",
) -> str:
    max_jd = _int(cfg, "max_jd_chars", 20_000)
    jd = (jd_text or "").strip()
    if len(jd) > max_jd:
        jd = jd[:max_jd] + "\n\n[... listing truncated ...]"
    # The candidate's own notes on the listing (dated timeline, joined
    # newest first by the caller). Empty → the slot renders NOTHING, so a
    # note-less screen is byte-identical to before. str.format ignores
    # unused kwargs, so a vault template predating {user_notes_part} keeps
    # working — it just doesn't show the notes.
    notes = (user_notes or "").strip()
    max_notes = _int(cfg, "max_user_notes_chars", 2000)
    if len(notes) > max_notes:
        notes = notes[:max_notes] + "\n[... notes truncated ...]"
    notes_part = ""
    if notes:
        header = str(cfg.get("user_notes_header", _FALLBACK_CONFIG["user_notes_header"]))
        notes_part = f"{header}{notes}\n"
    template = str(cfg.get("prompt_template", _FALLBACK_CONFIG["prompt_template"]))
    fields = {
        "corrections_block": render_corrections_block(corrections or [], cfg),
        "user_notes_part": notes_part,
        "company": company or "(unknown company)",
        "role": role or "(unknown role)",
        "location_part": f", {location}" if location else "",
        "jd_text": jd,
        "item_count": item_count,
        "profile": profile or "(no career items recorded yet)",
    }
    try:
        return template.format(**fields)
    except (KeyError, ValueError, IndexError):
        return _FALLBACK_CONFIG["prompt_template"].format(**fields)


def _parse_json_object(raw: str) -> dict[str, Any] | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```\s*$", "", text)
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    end = -1
    for i in range(start, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end < 0:
        return None
    try:
        parsed = json.loads(text[start:end])
    except Exception:  # noqa: BLE001
        return None
    return parsed if isinstance(parsed, dict) else None


def _str_list(value: Any, *, cap: int = 6, item_cap: int = 200) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for v in value:
        if isinstance(v, (str, int, float)):
            s = str(v).strip()
            if s:
                out.append(s[:item_cap])
        if len(out) >= cap:
            break
    return out


def parse_screen_output(raw: str, cfg: dict[str, Any] | None = None, *, model: str = "") -> ScreenVerdict | None:
    """Model text → ``ScreenVerdict``. ``None`` when unusable (no JSON, no
    numeric score). Score is clamped to 0-100; verdict comes from the bands."""
    parsed = _parse_json_object(raw)
    if parsed is None:
        return None
    score_raw = parsed.get("fit_score", parsed.get("score"))
    try:
        score = int(round(float(score_raw)))
    except (TypeError, ValueError):
        return None
    score = max(0, min(100, score))
    seniority = str(parsed.get("seniority", "") or "").strip().lower()
    if seniority not in {"under", "match", "over"}:
        seniority = ""
    return ScreenVerdict(
        fit_score=score,
        verdict=verdict_from_score(score, cfg),
        summary=str(parsed.get("summary", "") or "").strip()[:400],
        strengths=_str_list(parsed.get("strengths")),
        gaps=_str_list(parsed.get("gaps")),
        seniority=seniority,
        model=model,
    )


# ── The call ───────────────────────────────────────────────────────────────

async def screen_via_llm(
    *,
    jd_text: str,
    company: str,
    role: str,
    location: str = "",
    items: list[dict[str, Any]],
    corrections: list[dict[str, str]] | None = None,
    user_notes: str = "",
    agent: Agent | None,
    skill_loader: SkillLoader | None = None,
    cfg: dict[str, Any] | None = None,
) -> tuple[ScreenVerdict | None, str]:
    """Screen one listing. Returns ``(verdict, error)`` — exactly one is
    truthy. Never raises. ``error`` is a short reason code + detail the
    caller stamps on the listing (``screen_error``) so a failure is visible
    on the card, not swallowed.
    """
    config = cfg if cfg is not None else resolve_config(skill_loader)
    if not config.get("enabled", True):
        return None, "disabled"
    if agent is None:
        return None, "agent_unavailable"
    if not isinstance(jd_text, str) or not jd_text.strip():
        return None, "no_jd_text"

    profile = build_profile_text(
        items,
        max_items=_int(config, "max_items", 120),
        max_snippet_chars=_int(config, "max_item_snippet_chars", 400),
        max_profile_chars=_int(config, "max_profile_chars", 14_000),
    )
    prompt = build_screen_prompt(
        cfg=config, profile=profile, item_count=len(items), jd_text=jd_text,
        company=company, role=role, location=location,
        corrections=(corrections or [])[: _int(config, "max_correction_examples", 8)],
        user_notes=user_notes,
    )
    tier = str(config.get("llm_tier", "reasoning"))
    model_override = str(config.get("llm_model", "") or "").strip() or None
    max_tokens = _int(config, "llm_max_tokens", 4000)
    timeout = float(_int(config, "llm_timeout_seconds", 240))
    try:
        result = await asyncio.wait_for(
            agent.process_task(
                prompt, model_tier=tier, model=model_override, max_tokens=max_tokens,
            ),
            timeout=timeout,
        )
    except TimeoutError:
        log.warning("career-screener: LLM timed out after %.0fs (tier=%s)", timeout, tier)
        return None, f"llm_timeout: {int(timeout)}s"
    except Exception as exc:  # noqa: BLE001
        log.debug("career-screener: LLM call failed", exc_info=True)
        return None, f"llm_error: {type(exc).__name__}: {str(exc)[:160]}"
    if not isinstance(result, str) or not result.strip():
        return None, "llm_empty_response"
    verdict = parse_screen_output(result, config, model=model_override or f"{tier} tier")
    if verdict is None:
        log.debug("career-screener: output not parseable: %r", result[:200])
        return None, "llm_unparseable_output"
    return verdict, ""


__all__ = [
    "CONFIG_FILE",
    "SKILL_NAME",
    "SOURCE_AGENT",
    "SOURCE_USER_OVERRIDE",
    "USER_CORRECTION_SOURCES",
    "VERDICTS",
    "ScreenVerdict",
    "build_profile_text",
    "build_screen_prompt",
    "collect_verdict_corrections",
    "parse_screen_output",
    "render_corrections_block",
    "resolve_config",
    "screen_via_llm",
    "verdict_from_score",
]
