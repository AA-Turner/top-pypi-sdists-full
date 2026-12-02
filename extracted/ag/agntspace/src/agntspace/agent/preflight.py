"""Chat-turn pre-flight: detect structural-gap skill matches BEFORE
the LLM generates output, so the agent can surface gaps to the user
honestly instead of producing a generic fallback.

**The gap this closes**: the main agent loads every active skill body
into the system prompt and has the orchestrator's semantic skill
retrieval primitive available. But neither path proactively WARNS the
agent "this user input matches a skill that's structurally incomplete
— don't pretend you can execute it."

The 2026-04-28 archer-presentation case: user typed "archer futura
presentation style", `archer-presentation` skill was active in the
prompt with brand specs, the agent built a generic deck because the
skill had no `tools_granted` and no theme registered.

This pre-flight runs at the top of every chat turn:

1. Find skills that match the user's input (semantic + lexical).
2. For each match, classify: **executable** (triggers + tools_granted
   + every granted tool registered) / **structurally_incomplete**
   (missing triggers / tools_granted) / **broken_grants** (tools_granted
   references unregistered tools).
3. When the top match has structural gaps, inject a system-message
   hint into the chat history naming the gap + concrete fix
   instructions. The agent reads the hint, surfaces it to the user,
   and the user gets "I see archer-presentation matches but it has no
   tools_granted; here's exactly what to add" instead of a generic
   deck.

The hint is a **system-role message** prepended to the per-turn
history — NOT modified into the base system prompt. This preserves
prompt caching (no per-turn cache invalidation) and keeps the hint
scoped to the turn that detected the gap.

**Engine vs strategy split** (Rule 12): the matching thresholds + the
"do we instrument this" toggle live in
``defaults/skills/_meta/preflight-structural-gap/config/preflight.yaml``.
The hint TEMPLATE is also YAML so users can tune the agent's
phrasing without code changes.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)


# Conservative defaults — every knob is overridable via the
# `_meta/preflight-structural-gap` skill config (Rule 12 substrate).
_FALLBACK_CONFIG = {  # arch:deterministic — degraded-mode fallback when YAML absent; canonical knobs live in defaults/skills/_meta/preflight-structural-gap/config/preflight.yaml
    "enabled": True,
    "lexical_max_matches": 3,
    "semantic_top_k": 5,
    "semantic_min_score": 0.55,
    "max_hints_per_turn": 1,
    # A2 parked (2026-09-02): dispatch-start prerequisite check —
    # "all_granted" (refuse only when EVERY working tool needs a
    # disconnected connectable integration), "any_granted", or "off".
    "dispatch_prerequisite_check": "all_granted",
    "min_user_input_chars": 10,
    # B2 (2026-07-20): narrowing scope — "local_only" (default) or "always".
    # See narrow_scope() for the cache-churn rationale.
    "narrow_main_agent_tools_scope": "local_only",
    # 2026-05-27 gap-5 fix: when an EXECUTABLE skill matches the user
    # input, narrow the main agent's full ~85-tool surface to the
    # skill's tools_granted + a minimal read-only base. Closes the
    # "Who is X?" failure mode where the local LLM (qwen2.5:14b)
    # picked list_merge_proposals instead of query_memory_graph from
    # the wide tool set. Mirrors orchestrator.py's skill_scope pattern
    # (already used for subagent dispatch since session 71). Default ON
    # — fail-open at every boundary; only fires when EXACTLY ONE
    # executable match exists AND the narrowed set is non-empty.
    "narrow_main_agent_tools_to_matched_skill": True,
    # Minimal read-only tools always preserved when narrowing fires.
    # Keeps the agent able to search/load skill bodies even when the
    # matched skill's tools_granted doesn't list them. List form so
    # users can extend per-vault via YAML override.
    "minimal_tool_base": [
        "search_vault",
        "query_knowledge",
        "list_subagents",
        "load_skill",
        # Agent-parity reads (2026-07-02, Rule 25 axis D): the "never
        # fabricate — call this" family survives narrowing, else a
        # mismatched skill match recreates the silo per-turn.
        "system_status",
        "list_error_logs",
        "manage_error_log",
        "query_decisions",
        "llm_costs",
        "list_pending_proposals",
        "list_pending_confirmations",
        "finance_summary",
        "goal_summary",
    ],
    "hint_template": (
        "[Pre-flight skill match] The user's input matches the skill "
        "`{skill_name}`. Structural gaps detected: {gap_summary}. "
        "PROCEED with the request using the skill body's content as "
        "your best-effort blueprint — gaps mean the skill lacks one-"
        "click automation wiring, NOT that you should refuse. Pick "
        "reasonable defaults for unspecified detail; ask at most ONE "
        "sharp clarifying question, only if a true blocker. In your "
        "reply, briefly note what would need adding to the skill for "
        "full automation next time (e.g. `triggers:`, `tools_granted:`, "
        "register the missing theme). Best-effort execution + "
        "transparent gap disclosure — never silent fallback, never "
        "false refusal."
    ),
}


@dataclass
class StructuralMatch:
    """One matched skill with its structural classification."""

    skill_name: str
    title: str
    classification: str  # "executable" | "structurally_incomplete" | "broken_grants"
    match_kind: str       # "lexical" | "semantic"
    score: float
    missing_triggers: bool = False
    missing_tools_granted: bool = False
    unregistered_tools: list[str] = field(default_factory=list)

    @property
    def has_gaps(self) -> bool:
        return self.classification != "executable"

    @property
    def gap_summary(self) -> str:
        bits: list[str] = []
        if self.missing_triggers:
            bits.append("no triggers")
        if self.missing_tools_granted:
            bits.append("no tools_granted")
        if self.unregistered_tools:
            sample = ", ".join(self.unregistered_tools[:3])
            bits.append(f"granted tools not in registry ({sample})")
        return "; ".join(bits) if bits else "none"


# ── Pure helpers ────────────────────────────────────────────────────


def _resolve_config(skill_loader) -> dict:
    """Load preflight tuning knobs. Falls back to defaults on every
    failure mode (no loader, no skill, malformed YAML)."""
    cfg = dict(_FALLBACK_CONFIG)
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return cfg
    try:
        block = skill_loader.load_skill_config_file(
            "preflight-structural-gap", "preflight.yaml",
        )
    except Exception:
        return cfg
    if isinstance(block, dict):
        for k, v in block.items():
            if k in cfg and v is not None:
                cfg[k] = v
    return cfg


def _classify_skill(skill, registry) -> tuple[str, bool, bool, list[str]]:
    """Classify one skill's structural completeness.

    Returns a tuple of:
        (classification, missing_triggers, missing_tools_granted,
         unregistered_tools_list)

    Engine substrates (`_meta/*`) are always classified executable —
    they don't need user-facing surfaces.
    """
    cat = getattr(skill, "category", "") or ""
    if cat == "_meta":
        return "executable", False, False, []

    triggers = getattr(skill, "triggers", None) or []
    granted = getattr(skill, "tools_granted", None) or []

    missing_t = not (
        isinstance(triggers, list)
        and any(isinstance(t, str) and t.strip() for t in triggers)
    )
    missing_g = not (
        isinstance(granted, list)
        and any(isinstance(t, str) and t.strip() for t in granted)
    )

    if missing_t or missing_g:
        return "structurally_incomplete", missing_t, missing_g, []

    # Both triggers + tools_granted present — check that every granted
    # tool actually exists in the registry. Missing registry → no
    # check; we don't penalize a skill if we can't verify.
    unregistered: list[str] = []
    if registry is not None and hasattr(registry, "list_tools"):
        try:
            registered = {
                e.get("name") for e in (registry.list_tools() or [])
                if isinstance(e, dict) and isinstance(e.get("name"), str)
            }
            for tool in granted:
                if not isinstance(tool, str):
                    continue
                tn = tool.strip()
                if tn and tn not in registered:
                    unregistered.append(tn)
        except Exception:
            pass

    if unregistered:
        return "broken_grants", False, False, unregistered

    return "executable", False, False, []


def _lexical_matches(skill_loader, text: str, max_matches: int) -> list[tuple[str, float]]:
    """Run trigger-based match; return (skill_name, 1.0) tuples."""
    if skill_loader is None or not hasattr(skill_loader, "match_skills"):
        return []
    try:
        matches = skill_loader.match_skills(text)
    except Exception:
        return []
    out: list[tuple[str, float]] = []
    for s in matches[:max_matches]:
        name = getattr(s, "name", None)
        if isinstance(name, str) and name:
            out.append((name, 1.0))
    return out


def _semantic_matches(
    skill_loader, text: str, top_k: int, min_score: float,
) -> list[tuple[str, float]]:
    """Run Voyager semantic match; return (skill_name, score) tuples.

    Fail-open: no embedder, no fastembed, broken model → empty list,
    caller proceeds with lexical only.
    """
    if skill_loader is None or not hasattr(skill_loader, "find_matching_skills"):
        return []
    try:
        return skill_loader.find_matching_skills(
            text, top_k=top_k, min_score=min_score,
        ) or []
    except Exception:
        return []


def detect_structural_gaps(
    user_input: str,
    skill_loader,
    registry,
    *,
    config: dict | None = None,
) -> list[StructuralMatch]:
    """Pure analysis — find skills matching the user's input AND
    classify their structural completeness.

    Returns matches sorted with structural-gap matches FIRST so the
    caller surfaces gaps before passing through to executable matches.
    Within each group, sorted by descending score.

    Empty list when:
    * input is empty / too short
    * skill loader is None
    * config disables the pre-flight
    """
    cfg = config if isinstance(config, dict) else _resolve_config(skill_loader)
    if not cfg.get("enabled", True):
        return []
    if not isinstance(user_input, str):
        return []
    text = user_input.strip()
    if len(text) < int(cfg.get("min_user_input_chars", 10)):
        return []
    if skill_loader is None:
        return []

    skills_dict: dict[str, Any] = {}
    try:
        skills_dict = skill_loader.skills or {}
    except Exception:
        return []

    # Run both match paths and merge by skill name (best score wins).
    raw: dict[str, tuple[str, float]] = {}
    for name, score in _lexical_matches(
        skill_loader, text, int(cfg.get("lexical_max_matches", 3)),
    ):
        raw[name] = ("lexical", score)
    for name, score in _semantic_matches(
        skill_loader, text,
        int(cfg.get("semantic_top_k", 5)),
        float(cfg.get("semantic_min_score", 0.55)),
    ):
        prev = raw.get(name)
        if prev is None or score > prev[1]:
            raw[name] = ("semantic" if prev is None else prev[0], score)

    out: list[StructuralMatch] = []
    for name, (kind, score) in raw.items():
        skill = skills_dict.get(name)
        if skill is None:
            continue
        if getattr(skill, "status", "active") != "active":
            continue
        cls, mt, mg, unreg = _classify_skill(skill, registry)
        out.append(StructuralMatch(
            skill_name=name,
            title=getattr(skill, "title", name) or name,
            classification=cls,
            match_kind=kind,
            score=float(score),
            missing_triggers=mt,
            missing_tools_granted=mg,
            unregistered_tools=unreg,
        ))

    # Gaps first (lexicographic on classification ensures
    # broken_grants and structurally_incomplete come before
    # executable). Within a classification, descending score.
    def sort_key(m: StructuralMatch) -> tuple[int, float]:
        return (
            0 if m.has_gaps else 1,
            -m.score,
        )

    out.sort(key=sort_key)
    return out


def render_hint(match: StructuralMatch, template: str) -> str:
    """Render the system-message hint from the YAML template."""
    return template.format(
        skill_name=match.skill_name,
        skill_title=match.title,
        gap_summary=match.gap_summary,
        match_kind=match.match_kind,
        score=match.score,
    )


def build_preflight_hints(
    user_input: str,
    skill_loader,
    registry,
    *,
    config: dict | None = None,
) -> list[str]:
    """High-level: produce up to N hint strings for the agent to read
    before generating output. Empty list when nothing matters.

    The returned strings are ready to inject as system-role messages.
    """
    cfg = config if isinstance(config, dict) else _resolve_config(skill_loader)
    if not cfg.get("enabled", True):
        return []
    matches = detect_structural_gaps(
        user_input, skill_loader, registry, config=cfg,
    )
    template = str(cfg.get("hint_template") or _FALLBACK_CONFIG["hint_template"])
    cap = int(cfg.get("max_hints_per_turn", 1))
    hints: list[str] = []
    for m in matches:
        if not m.has_gaps:
            break  # Once we hit executable, nothing past needs surfacing.
        hints.append(render_hint(m, template))
        if len(hints) >= cap:
            break
    return hints


# ── Gap-5 main-agent tool narrowing (2026-05-27) ────────────────────


def resolve_top_executable_match(
    user_input: str,
    skill_loader,
    registry,
    *,
    config: dict | None = None,
) -> StructuralMatch | None:
    """Find the highest-scoring EXECUTABLE skill match for the user's
    input.

    Returns ``None`` when:
    * no matches at all
    * only structurally-incomplete / broken-grants matches exist (gaps
      are already surfaced via ``build_preflight_hints`` — they don't
      get a tool-narrowing path because their tools_granted is broken)
    * preflight is disabled

    The returned match is suitable for narrowing the main agent's
    tool surface to ONLY that skill's ``tools_granted`` for this turn.
    Mirrors the orchestrator's ``skill_scope`` mechanism (subagent
    dispatch) but applied to the chat path.
    """
    matches = detect_structural_gaps(
        user_input, skill_loader, registry, config=config,
    )
    # detect_structural_gaps sorts gaps-first, then executable matches
    # descending by score. We want the FIRST executable match (highest
    # score among the executable subset).
    for m in matches:
        if not m.has_gaps:
            return m
    return None


def narrow_tool_defs_for_skill(
    tool_defs: list[dict] | None,
    skill,
    *,
    minimal_base: list[str] | None = None,
) -> list[dict] | None:
    """Filter ``tool_defs`` to ONLY the skill's ``tools_granted`` plus
    a minimal read-only base.

    Returns the ORIGINAL ``tool_defs`` (not a copy) when narrowing
    would be wrong:
    * ``tool_defs`` is None / empty → can't narrow what isn't there
    * ``skill`` is None / has no ``tools_granted`` → no narrowing target
    * narrowed set would be empty (e.g. every grant is unregistered) →
      fail-open to full set rather than crippling the agent

    Returns a NEW list when narrowing fires. The caller can detect "did
    narrowing happen" by identity check: ``narrowed is not tool_defs``.

    Pure function — no side effects, no logging. The caller emits the
    activity event + decision row.
    """
    if not tool_defs or skill is None:
        return tool_defs
    granted = getattr(skill, "tools_granted", None) or []
    if not (isinstance(granted, list) and granted):
        return tool_defs
    base = set(minimal_base) if minimal_base else set()
    allowed = set(granted) | base
    narrowed = [t for t in tool_defs if isinstance(t, dict) and t.get("name") in allowed]
    if not narrowed:
        return tool_defs
    return narrowed


def narrow_scope(config: dict | None) -> str:
    """B2 (2026-07-20): WHERE gap-5 main-agent narrowing applies.

    ``local_only`` (default) — narrow only in local mode. The failure mode
    narrowing fixes is a SMALL-model confusion (qwen2.5:14b picking
    ``list_merge_proposals`` from 85 tools); cloud models select correctly
    from the wide surface, and per-turn narrowing there CHURNS the tools
    array — tools precede the system prompt in the provider prompt-cache
    hash, so every match/no-match flip re-bills the entire ~38K-token
    stable prefix. ``always`` restores the pre-B2 behavior.
    """
    raw = ""
    if isinstance(config, dict):
        raw = str(config.get("narrow_main_agent_tools_scope", "") or "").strip().lower()
    return raw if raw in ("local_only", "always") else "local_only"


def should_narrow_main_agent_tools(config: dict | None) -> bool:
    """Policy gate: is gap-5 main-agent tool narrowing enabled?

    Defaults to True per the shipped YAML. Users opt out per-vault by
    setting ``narrow_main_agent_tools_to_matched_skill: false`` in
    ``_meta/preflight-structural-gap/config/preflight.yaml``.
    """
    if not isinstance(config, dict):
        return bool(_FALLBACK_CONFIG.get("narrow_main_agent_tools_to_matched_skill", True))
    val = config.get("narrow_main_agent_tools_to_matched_skill")
    if val is None:
        return bool(_FALLBACK_CONFIG.get("narrow_main_agent_tools_to_matched_skill", True))
    return bool(val)


def resolve_minimal_tool_base(config: dict | None) -> list[str]:
    """Extract the minimal-tool-base list from YAML config.

    Falls back to the engine default when YAML is missing / malformed.
    Returns a fresh list each call so callers can't mutate the cache.
    """
    if isinstance(config, dict):
        val = config.get("minimal_tool_base")
        if isinstance(val, list):
            cleaned = [t for t in val if isinstance(t, str) and t.strip()]
            if cleaned:
                return cleaned
    fb = _FALLBACK_CONFIG.get("minimal_tool_base", [])
    return list(fb) if isinstance(fb, list) else []


# ── Dispatch-start prerequisites (bots A2 parked, 2026-09-02) ─────────────


class IntegrationPrerequisiteMissing(ValueError):
    """A skill-scoped dispatch cannot do its job: the granted tools need an
    integration the user can connect but has not. Raised BEFORE the first
    LLM call so the caller gets one structured refusal instead of N failing
    tool calls; ``as_tool_result`` is the same shape the mid-task refusal
    (``ToolExecutor._not_connected``) returns, so the chat connect card and
    the integration-gap detector see one thing."""

    def __init__(self, *, skill: str | None, integrations: list[dict], tools: list[str]) -> None:
        self.skill = skill or ""
        self.integrations = list(integrations)
        self.tools = list(tools)
        names = ", ".join(i.get("display_name") or i.get("integration", "?") for i in self.integrations)
        super().__init__(
            f"skill {self.skill or '?'} needs {names} — not connected (tools: {', '.join(self.tools)})",
        )

    @property
    def integration(self) -> str:
        return str(self.integrations[0].get("integration", "")) if self.integrations else ""

    @property
    def error_type(self) -> str:
        return f"not_connected:{self.integration}" if self.integration else "not_connected"

    def as_tool_result(self) -> dict:
        from agntspace.agent.tools import ToolExecutor

        base = ToolExecutor._not_connected(self.integration or "unknown")
        return {
            **base,
            "preflight": True,
            "skill": self.skill,
            "tools": list(self.tools),
            "integrations": [dict(i) for i in self.integrations],
        }


def missing_integrations_for_tools(tool_names, registry) -> list[dict]:
    """Integrations the named tools depend on that are registered
    ``connectable`` (the user can set them up in Settings) and currently
    report disconnected. A tool with no integration, an unknown tool, a
    connected integration, or a non-connectable one (no service object at
    all — a deployment fact, not a user choice) never counts."""
    tools = getattr(registry, "_tools", None) or {}
    integrations = getattr(registry, "_integrations", None) or {}
    out: dict[str, dict] = {}
    for name in tool_names or []:
        tool = tools.get(name)
        integ_name = getattr(tool, "integration", None) if tool is not None else None
        if not integ_name:
            continue
        integ = integrations.get(integ_name)
        if integ is None or not getattr(integ, "connectable", False):
            continue
        try:
            connected = bool(integ.status_fn())
        except Exception:
            connected = False
        if connected:
            continue
        entry = out.setdefault(integ_name, {
            "integration": integ_name,
            "display_name": getattr(integ, "display_name", integ_name),
            "tools": [],
        })
        entry["tools"].append(name)
    return list(out.values())


def dispatch_prerequisite_verdict(
    granted,
    registry,
    *,
    config: dict | None,
    minimal_base,
) -> dict | None:
    """None = proceed. Otherwise ``{integrations, tools, granted}`` naming
    what is missing. ``all_granted`` (default) refuses only when EVERY
    granted tool outside the minimal read base is unreachable — a skill with
    one usable tool can still do some of its job and the mid-task refusal
    covers the rest; ``any_granted`` refuses on the first unreachable tool;
    ``off`` disables the check."""
    cfg = config if isinstance(config, dict) else {}
    mode = str(cfg.get("dispatch_prerequisite_check", "all_granted") or "all_granted").strip().lower()
    if mode == "off":
        return None
    base = set(minimal_base or [])
    work = [t for t in (granted or []) if isinstance(t, str) and t not in base]
    if not work:
        return None
    missing = missing_integrations_for_tools(work, registry)
    if not missing:
        return None
    blocked = {t for m in missing for t in m["tools"]}
    if mode != "any_granted" and blocked != set(work):
        return None
    return {"integrations": missing, "tools": sorted(blocked), "granted": list(work)}
