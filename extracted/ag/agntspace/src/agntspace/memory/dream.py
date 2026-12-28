"""Memory dreaming — three-phase consolidation engine.

This is the **engine** for Phase 6 (Memory Dreaming) of the Rule 12
migration plan. It is deliberately thin: all strategy lives in the three
``memory-dream-*`` skills (SKILL.md files + config/schedule.yaml). This
module's only job is to:

  1. Read the right input set for each phase (light: recent chat turns;
     deep: hippocampal episodes from the last 24h; REM: neocortical
     triples from the last 7 days).
  2. Build the LLM call from the skill's system prompt + the input set.
  3. Call the LLM at the right model tier (read from skill config).
  4. Parse the LLM's structured JSON response against the documented
     schema in the skill.
  5. Write the resulting triples through ``KnowledgeGraph.add_triple``
     with the right ``system_layer``, ``episode_id``, ``situational_context``,
     ``affective_weight``, ``justified_by``, and ``epistemic_status``.
  6. Emit ``ActivityLogger`` and ``DecisionLogger`` events for the cycle.
  7. Return a structured result the cron / agent / API can inspect.

**The engine contains zero hardcoded thresholds, prompts, or rules.**
Every knob comes from the skill config YAML. If you find yourself wanting
to tune behavior here, you're touching the wrong file — edit the skill
or its config instead. (And if the arch test catches you, that's the
test working as designed.)

**The engine never crashes the cron loop.** Every phase wraps its work
in try/except, records failures via the work queue (so they retry with
exponential backoff), and returns a result dict instead of raising. A
broken LLM provider should not silently kill the consolidation pipeline.

Architecture: see CLAUDE.md Rule 12 + the docstring on
``KnowledgeGraph.add_triple`` for the CLS field semantics, and the three
SKILL.md files under ``defaults/skills/core/memory-dream-*/`` for the
strategy each phase implements.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from agntspace.llm.base import TerminalProviderRejection, log_llm_failure

if TYPE_CHECKING:
    from agntspace.llm.base import LLMProvider
    from agntspace.memory.graph import KnowledgeGraph
    from agntspace.skills.loader import SkillLoader

log = logging.getLogger(__name__)


# ── Phase identifiers ──────────────────────────────────────────────────────
# These are stable internal symbols, not user-facing strategy. They appear
# in activity events, decision rationales, and the skill names. Treat them
# as ASCII identifiers per Rule 11.

PHASE_LIGHT = "light"
PHASE_DEEP = "deep"
PHASE_REM = "rem"


@dataclass(frozen=True)
class _RejectionOutcome:
    """A validated mutation, or the concrete reason a proposal was refused."""

    reason: Literal[
        "applied", "invalid_proposal", "invalid_target_id", "target_missing",
        "invalid_evidence", "insufficient_evidence", "explicit_authority",
        "already_rejected",
    ]
    contested: bool = False

    @property
    def applied(self) -> bool:
        return self.reason == "applied"


def _empty_rem_diagnostics() -> dict:
    """None means the phase has not observed that value, never measured zero."""
    return {
        "outcome": "not_run",
        "recent_evidence_inputs": 0,
        "standing_belief_inputs": 0,
        "undated_inputs": 0,
        "eligible_non_explicit_inputs": 0,
        "episode_candidates": None,
        "proposed_patterns": None,
        "proposed_rejections": None,
        "proposed_consolidations": None,
        "evaluated_rejections": 0,
        "refused_rejections": {},
        "rejections_limited": 0,
        "explicit_beliefs_contested": 0,
        "invalid_output_fields": [],
        "pattern_refusals": {},
        "consolidation_refusals": 0,
    }


def _count_reason(counts: dict, reason: str) -> None:
    counts[reason] = counts.get(reason, 0) + 1

_SKILL_NAME = {
    PHASE_LIGHT: "memory-dream-light",
    PHASE_DEEP: "memory-dream-deep",
    PHASE_REM: "memory-dream-rem",
}


# ── Structured-output schemas (Fable-era P2, 2026-06-10) ────────────────────
# These are PARSER CONTRACTS, not strategy: each schema is bound 1:1 to the
# envelope its writer reads (_write_light_episode / _write_deep_outputs /
# _write_rem_outputs). When the active cloud model supports GA structured
# outputs, the API ENFORCES these shapes — eliminating the malformed-envelope
# bug class (junk entities from prose-wrapped JSON, bare-list envelopes,
# missing keys, fenced-markdown noise) at the source. Local / non-supporting
# models skip enforcement entirely; the defensive isinstance guards in the
# writers remain the enforcement layer there and are NEVER removed.
#
# Two deliberate constraints BEYOND the parsers' tolerance:
# - ``epistemic_status`` is enum-locked to believed|uncertain — the CLS
#   safety rail "dream phases never auto-promote to verified" enforced at
#   the API level for cloud calls (the writers previously passed whatever
#   the LLM emitted straight into add_triple).
# - ``knowledge_type`` is enum-locked to the five CLS types.
# Nullable fields use anyOf[T, null] + required so the model can decline
# (emit null) and the writers' ``or fallback`` defaults take over —
# e.g. a null episode_id yields the caller's deterministic fallback id.
#
# Schedule knob: ``structured_output: true`` (default ON) in each phase's
# config/schedule.yaml — flip false to force the legacy free-form path.

_CLS_KNOWLEDGE_TYPES = ("declarative", "episodic", "procedural", "normative", "intentional")  # arch:deterministic — CLS engine vocabulary (triple dataclass contract), not strategy
_DREAM_EPISTEMIC_STATUSES = ("believed", "uncertain")  # arch:deterministic — CLS safety rail: dreams never auto-promote to verified


def _clamp_dream_epistemic(value: object) -> str:
    """Code-enforce CLS safety rail #2 at the dream→graph boundary (§9.18).

    "Dream phases never auto-promote to verified" was enum-enforced ONLY by
    the structured-output schema — on a local model or with
    ``structured_output: false``, the writers passed the LLM's raw string
    into ``add_triple``, which stores ``"verified"`` verbatim. The rail is a
    convention→guard move (same class as the §9.2 writer guard): whatever
    the model emits, a dream write is ``believed`` at most. ``uncertain``
    passes through; ``verified`` (an auto-promote attempt) is clamped WITH a
    warning so the attempt stays visible; anything else — junk, casing,
    unknown labels — clamps silently to ``believed``.
    """
    s = str(value or "").strip().lower()
    if s in _DREAM_EPISTEMIC_STATUSES:
        return s
    if s == "verified":
        log.warning(
            "dream write attempted epistemic_status='verified' — clamped to "
            "'believed' (CLS rail #2: dreams never auto-promote; §9.18)",
        )
    return "believed"


def _dream_triple_schema(**extra_properties: dict) -> dict:
    """Schema for one dream-emitted triple; phase variants add extra fields
    (deep: rationale + justified_by_episodes; rem: justified_by_neocortical_ids).
    All properties required — the model fills every field; the writers'
    defaults become dead-but-harmless on the enforced path."""
    props: dict = {
        "subject": {"type": "string"},
        "predicate": {"type": "string"},
        "object": {"type": "string"},
        "subject_type": {"type": "string"},
        "object_type": {"type": "string"},
        "knowledge_type": {"type": "string", "enum": list(_CLS_KNOWLEDGE_TYPES)},
        "epistemic_status": {"type": "string", "enum": list(_DREAM_EPISTEMIC_STATUSES)},
        "confidence": {"type": "number"},
    }
    props.update(extra_properties)
    return {
        "type": "object",
        "properties": props,
        "required": list(props.keys()),
        "additionalProperties": False,
    }


def _closed_choice_schema(schema: dict, names: list[str]) -> dict:
    """``schema`` with every triple's ``predicate`` limited to ``names`` and a
    ``proposed_predicate`` beside it: the model chooses from the vocabulary, or
    says in its own words what is missing. The phase schemas themselves are
    left as they are (the vocabulary can change while the process runs)."""
    import copy

    out = copy.deepcopy(schema)

    def walk(node: object) -> None:
        if isinstance(node, dict):
            props = node.get("properties")
            if isinstance(props, dict) and "predicate" in props and "subject" in props:
                props["predicate"] = {"type": "string", "enum": list(names)}
                props["proposed_predicate"] = {"type": "string"}
                required = node.get("required")
                if isinstance(required, list) and "proposed_predicate" not in required:
                    required.append("proposed_predicate")
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(out)
    return out


def _chosen_predicate(triple: dict) -> str:
    """The predicate a dream triple asks for.

    A model shown the vocabulary answers ``related_to`` when nothing fits and
    writes what it would have used in ``proposed_predicate``. That wording is
    what goes to the write gate: there it resolves if it is another name of a
    real predicate, and is otherwise counted as a gap and kept on the fact.
    A ``related_to`` with nothing proposed stays ``related_to`` (and the
    writers drop it, as before)."""
    from agntspace.memory.ontology import normalize_predicate_name

    predicate = str(triple.get("predicate") or "").strip()
    if predicate.lower() == "related_to":
        proposed = normalize_predicate_name(triple.get("proposed_predicate"))
        if proposed and proposed != "related_to":
            return proposed
    return predicate


def _light_output_schema() -> dict:
    """{"episodes": [...]} wrapper — BOTH light parse paths (batch + per-unit)
    accept this wrapper alongside the legacy bare-array shape."""
    situational = {
        "type": "object",
        "properties": {
            "mood": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "who_was_present": {"type": "array", "items": {"type": "string"}},
            "surprise_level": {"anyOf": [{"type": "number"}, {"type": "string"}, {"type": "null"}]},
            "source_quote": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "time_of_day": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "surrounding_topics": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "mood", "who_was_present", "surprise_level",
            "source_quote", "time_of_day", "surrounding_topics",
        ],
        "additionalProperties": False,
    }
    episode = {
        "type": "object",
        "properties": {
            "source_ref": {"type": "string"},
            # null → the writer's deterministic fallback episode_id wins.
            "episode_id": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            "affective_weight": {"type": "number"},
            "situational_context": situational,
            "triples": {"type": "array", "items": _dream_triple_schema()},
        },
        "required": [
            "source_ref", "episode_id", "affective_weight",
            "situational_context", "triples",
        ],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {"episodes": {"type": "array", "items": episode}},
        "required": ["episodes"],
        "additionalProperties": False,
    }


def _deep_output_schema() -> dict:
    """Dict envelope read by _write_deep_outputs."""
    triple = _dream_triple_schema(
        rationale={"type": "string"},
        justified_by_episodes={"type": "array", "items": {"type": "string"}},
    )
    return {
        "type": "object",
        "properties": {
            "neocortical_triples": {"type": "array", "items": triple},
            "predictions_validated": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "triple_id_predicted": {"type": "integer"},
                        "outcome": {"type": "string", "enum": ["confirmed", "surprising"]},
                    },
                    "required": ["triple_id_predicted", "outcome"],
                    "additionalProperties": False,
                },
            },
            "contradictions_surfaced": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "existing_triple_id": {"type": "integer"},
                        "extracted_subject": {"type": "string"},
                        "extracted_predicate": {"type": "string"},
                        "extracted_object": {"type": "string"},
                    },
                    "required": [
                        "existing_triple_id", "extracted_subject",
                        "extracted_predicate", "extracted_object",
                    ],
                    "additionalProperties": False,
                },
            },
        },
        "required": [
            "neocortical_triples", "predictions_validated", "contradictions_surfaced",
        ],
        "additionalProperties": False,
    }


def _rem_output_schema() -> dict:
    """Dict envelope read by _write_rem_outputs."""
    triple = _dream_triple_schema(
        rationale={"type": "string"},
        justified_by_neocortical_ids={"type": "array", "items": {"type": "integer"}},
    )
    return {
        "type": "object",
        "properties": {
            "neocortical_triples_added": {"type": "array", "items": triple},
            "hypotheses_rejected": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "rejected_triple_id": {"type": "integer"},
                        "reason": {"type": "string"},
                        # 2026-08-23: was ``defeating_evidence_episode_ids``
                        # (strings) — episode ids the payload NEVER contained,
                        # so an honest model could not construct a single valid
                        # rejection and the counterfactual layer stayed empty
                        # for the system's whole life. The defeating evidence
                        # is now the same vocabulary the model receives: the
                        # integer ids of this week's neocortical triples. The
                        # writer resolves every cited id against the graph —
                        # a fabricated id cannot pass (Rule 16).
                        "defeating_evidence_triple_ids": {
                            "type": "array", "items": {"type": "integer"},
                        },
                        # null → no replacement; writer skips _add_rem_neocortical.
                        "replacement_triple": {"anyOf": [triple, {"type": "null"}]},
                    },
                    "required": [
                        "rejected_triple_id", "reason",
                        "defeating_evidence_triple_ids", "replacement_triple",
                    ],
                    "additionalProperties": False,
                },
            },
            "episodes_consolidated": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"episode_id": {"type": "string"}},
                    "required": ["episode_id"],
                    "additionalProperties": False,
                },
            },
        },
        "required": [
            "neocortical_triples_added", "hypotheses_rejected", "episodes_consolidated",
        ],
        "additionalProperties": False,
    }


_PHASE_OUTPUT_SCHEMAS = {  # arch:deterministic — parser-contract schemas, 1:1 with the _write_* envelope readers
    PHASE_LIGHT: _light_output_schema(),
    PHASE_DEEP: _deep_output_schema(),
    PHASE_REM: _rem_output_schema(),
}


# ── Justification validity (2026-06-08) ─────────────────────────────────────
# Deep + REM both write neocortical triples with a ``justified_by`` chain.
# The fabrication class the VRD bug exposed: the LLM staples a conclusion onto
# a cluster of episodes that mention NEITHER of the conclusion's endpoints
# (e.g. ``(Anders, related_to, "VRD is not a good place to work")`` "justified"
# by 10 Spanish-restaurant episodes). The sweep's Class H catches these
# retroactively; this gate catches them at WRITE time so the fabricated belief
# never lands. Symmetric with Class H — see ``_related_to_evidence_unsupported``
# in memory/graph.py.

# Runtime import (NOT TYPE_CHECKING): dream already depends on graph, so this
# is acyclic. ``_significant_tokens`` is the shared lexical primitive.
from agntspace.memory.graph import _significant_tokens, validate_justified_by  # noqa: E402


def _endpoint_evidence_tokens(triple: dict) -> set[str]:
    """Significant tokens describing what a justifying triple is ABOUT — its
    subject/object names (slug + de-slugged), object literal, source quote, and
    notes. ``add_triple`` stores subject/object as registry SLUGS, so the
    ``replace("-", " ")`` de-slug keeps multi-word names (``anders-bj-rk`` ->
    {anders} from the slug, plus the canonical form lives in source_quote)."""
    toks: set[str] = set()
    if not isinstance(triple, dict):
        return toks
    for field in ("subject", "object"):
        val = triple.get(field)
        if val:
            toks |= _significant_tokens(val)
            toks |= _significant_tokens(str(val).replace("-", " "))
    lit = triple.get("object_literal")
    if lit:
        toks |= _significant_tokens(lit)
    sc = triple.get("situational_context") or {}
    if isinstance(sc, dict):
        toks |= _significant_tokens(sc.get("source_quote"))
    for note in triple.get("notes") or []:
        toks |= _significant_tokens(note)
    return toks


def _justification_supports(subject: object, obj: object, justifying: list[dict]) -> bool:
    """True iff the cited justifying triples' evidence mentions at least one of
    the candidate conclusion's endpoints. Conservative + symmetric with the
    sweep's Class H:

      - **No justifying triples / no extractable evidence** -> True (KEEP).
        Absence can't prove fabrication; gating on it would reject
        legitimate-but-thinly-cited cross-episode synthesis.
      - **Evidence mentions >= 1 endpoint** -> True (KEEP). Synthesis about the
        same subject across episodes lands here (the deep/REM happy path:
        the candidate's subject equals the justifying triples' subject).
      - **Evidence exists but mentions NEITHER endpoint** -> False (REJECT).
        The cited sources demonstrably do not support the conclusion (VRD).
    """
    evidence: set[str] = set()
    for jt in justifying:
        evidence |= _endpoint_evidence_tokens(jt)
    if not evidence:
        return True  # nothing to contradict -> conservative keep

    subj_tokens = _significant_tokens(subject) | _significant_tokens(
        str(subject).replace("-", " ")
    )
    obj_tokens: set[str] = set()
    if obj is not None:
        obj_tokens = _significant_tokens(obj) | _significant_tokens(
            str(obj).replace("-", " ")
        )
    return bool((subj_tokens & evidence) or (obj_tokens & evidence))


# ── Result shape ───────────────────────────────────────────────────────────


def _empty_result(phase: str) -> dict:
    """Standard result shape for any dream phase invocation."""
    return {
        "phase": phase,
        "success": True,
        "skill_loaded": False,
        "input_units": 0,
        "triples_written": 0,
        "rejected_hypotheses": 0,
        "predictions_validated": 0,
        "contradictions_surfaced": 0,
        "episodes_consolidated": 0,
        "dropped_related_to": 0,
        "model_tier": None,
        "duration_ms": 0,
        "skipped_reason": None,
        "error": None,
    }


# ── Schedule loading ───────────────────────────────────────────────────────


def load_phase_schedule(loader: SkillLoader, phase: str) -> dict:
    """Load a dream phase's schedule.yaml.

    Returns the parsed dict, or an empty dict if the loader is missing
    or the file isn't there. The handler treats an empty schedule as
    "use the documented defaults" — never as "fail the run". Engine
    must be tolerant of missing strategy files.
    """
    skill = _SKILL_NAME.get(phase)
    if not skill or loader is None:
        return {}
    try:
        data = loader.load_skill_config_file(skill, "schedule.yaml")
    except Exception:
        log.debug("dream: schedule.yaml load failed for %s", phase, exc_info=True)
        return {}
    return data if isinstance(data, dict) else {}


# ── Episode ID generation ──────────────────────────────────────────────────


def make_episode_id(source_ref: str, when: datetime | None = None) -> str:
    """Generate an episode_id of the form ``ep-<iso8601>-<short_hash>``.

    The ISO timestamp orders episodes chronologically when listed; the
    short hash disambiguates episodes that fall within the same minute
    (which happens during rapid chat turns). Hash is 4 hex chars from
    sha1 of the source_ref — enough to disambiguate ~65k siblings,
    cheap to compute, and stable across runs (so the same source_ref
    at the same minute always produces the same id, which lets retries
    be idempotent).
    """
    when = when or datetime.now(UTC)
    iso_minute = when.strftime("%Y-%m-%dT%H:%M:00")
    h = hashlib.sha1(source_ref.encode("utf-8", errors="replace")).hexdigest()[:4]
    return f"ep-{iso_minute}-{h}"


# ── JSON extraction from LLM output ────────────────────────────────────────


_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\}|\[.*?\])\s*```", re.DOTALL)


def extract_json_from_response(response: str) -> Any:
    """Pull a JSON object or array out of the LLM's response.

    LLMs at fast/capable tiers reliably wrap structured output in
    fenced ```json blocks but sometimes return bare JSON. This helper
    tries the fenced form first, then falls back to "find the first
    { or [ and parse from there". Returns ``None`` on failure rather
    than raising — the dream phase must degrade gracefully when the
    LLM produces malformed output.
    """
    if not response or not isinstance(response, str):
        return None

    # Try fenced block first
    match = _JSON_BLOCK_RE.search(response)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            log.debug("dream: fenced JSON block parse failed; trying bare")

    # Fallback: find the first { or [ and use json.loads directly.
    # The naive depth-scan approach fails on JSON where keys or values
    # contain literal brace/bracket characters (e.g. {"{": null}) because
    # it can't distinguish structural delimiters from string contents.
    # json.loads handles this correctly, so we just try increasingly
    # large slices of the response starting from the first opener.
    #
    # **Opener priority matters**: when the response starts with `[`,
    # trying `{` first picks up the FIRST inner episode dict and
    # silently drops the rest via raw_decode. For batch responses with
    # multiple episodes, that loses N-1 episodes. We pick the opener
    # whose first occurrence is EARLIEST in the response, breaking ties
    # by preferring the actual leading character.
    response = response.strip()
    brace = response.find("{")
    bracket = response.find("[")
    if brace == -1 and bracket == -1:
        return None
    # Build an ordered opener list: earliest opener wins; if equal (or
    # one is -1), the other goes first.
    if brace == -1:
        openers = ("[",)
    elif bracket == -1:
        openers = ("{",)
    elif bracket < brace:
        openers = ("[", "{")
    else:
        openers = ("{", "[")

    for opener in openers:
        start = response.find(opener)
        if start == -1:
            continue
        # Try parsing from the opener to progressively earlier endpoints.
        # json.loads will tell us exactly when the JSON ends.
        candidate = response[start:]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass
        # If that failed (trailing garbage after the JSON), try a raw
        # parse which may succeed on a prefix — json.JSONDecoder can
        # handle this via raw_decode.
        try:
            decoder = json.JSONDecoder()
            obj, _ = decoder.raw_decode(candidate)
            return obj
        except (json.JSONDecodeError, ValueError):
            pass
    return None


# ── DreamPhaseHandler ──────────────────────────────────────────────────────


class DreamPhaseHandler:
    """Three-phase memory consolidation engine.

    Constructed once per process and reused for all dream invocations.
    Holds references to the knowledge graph, skill loader, LLM provider,
    and (optionally) activity / decision loggers and a model router for
    tier resolution. None of the references are required — when something
    is missing, the corresponding behavior degrades gracefully (no LLM
    means the phase records 'no extraction performed' and exits cleanly).
    """

    def __init__(
        self,
        graph: KnowledgeGraph,
        skill_loader: SkillLoader | None = None,
        llm: LLMProvider | None = None,
        model_router: object | None = None,
        activity_logger: object | None = None,
        decision_logger: object | None = None,
        cost_tracker: object | None = None,
        contract: object | None = None,
    ) -> None:
        self._graph = graph
        self._skill_loader = skill_loader
        self._llm = llm
        self._model_router = model_router
        self._activity = activity_logger
        self._decisions = decision_logger
        # Privacy gate (threat-model §9.12): light dream reads raw journal/user
        # units and sends them to the LLM. A unit whose source is under a gated
        # directory must be excluded from cloud-LLM context (owner decision
        # 2026-07-16, enforce-by-exclusion). No-op in local mode / when unwired.
        self._contract = contract
        # Cost attribution for dream LLM calls (2026-07-14): without this,
        # dream-phase writes have NO model attribution in per-file provenance
        # (cost_log rows are the model source — the known coverage hole).
        self._cost_tracker = cost_tracker
        # E4: the deep cycle validates + prunes pending predictions through the
        # PredictionEngine. It's resolved at run time via the engine's graph
        # back-reference (``graph._prediction_engine``, set in
        # PredictionEngine.__init__ on this same graph instance); this direct
        # attr is the test/override hook. Absent → those steps no-op (graceful).
        self._prediction_engine: object | None = None
        # Serialize dream phases so concurrent cron firings don't
        # race on graph reads/writes. Light + deep could overlap if
        # light runs long and deep fires on schedule.
        self._phase_lock = asyncio.Lock()

    def _is_under_gated_dir(self, path: str) -> bool:
        """Whether ``path`` is in a gated folder, whatever the privacy mode:
        the tag a light-dream fact carries so a later cloud-mode reader can
        withhold it. In local mode the unit is processed and its facts are
        tagged; before 2026-11-10 they were written with no tag and no source
        file, and nothing could tell them from any other fact."""
        contract = getattr(self, "_contract", None)
        if contract is None or not path or not hasattr(contract, "is_under_gated_dir"):
            return False
        try:
            return bool(contract.is_under_gated_dir(path))
        except Exception:
            return True

    def _sift_gated_facts(self, triples: list[dict]) -> tuple[list[dict], int, bool]:
        """``(facts to process, how many were withheld, whether any input
        is from a gated folder)`` for a deep or REM run.

        Both phases serialise their input facts into a prompt. In cloud mode
        the facts read from a gated folder are left out and counted. In local
        mode they are processed, and what the run writes is tagged, because a
        pattern drawn from gated facts is gated content under a new name."""
        graph = self._graph
        judge = getattr(graph, "_fact_gated", None)
        if not callable(judge):
            return triples, 0, False
        contract = getattr(self, "_contract", None)
        try:
            from agntspace.security.gated_sources import GatedSourceCheck
            cloud = GatedSourceCheck(contract).cloud()
        except Exception:
            cloud = True
        kept: list[dict] = []
        withheld = 0
        any_gated = False
        for t in triples:
            gated = isinstance(t, dict) and bool(judge(t))
            if gated and cloud:
                withheld += 1
                continue
            any_gated = any_gated or gated
            kept.append(t)
        return kept, withheld, any_gated

    def _is_gated_for_cloud(self, path: str) -> bool:
        """True when a light-dream unit's source is under a gated directory and
        must be kept out of cloud-LLM context (threat-model §9.12). Reuses the
        single gate (Rule 12/18). No-op in local mode / when no contract is
        wired (tests, minimal installs)."""
        contract = getattr(self, "_contract", None)
        if contract is None or not hasattr(contract, "is_gated_for_cloud"):
            return False
        try:
            return bool(contract.is_gated_for_cloud(path))
        except Exception:
            return True  # an unreadable gate withholds

    # ── Phase entry points ─────────────────────────────────────────────────

    async def run_light(self, recent_units: list[dict]) -> dict:
        """Light dream — capture recent experience as hippocampal episodes.

        ``recent_units`` is a list of dicts shaped like::

            {
                "source_unit": "chat_turn|journal_entry|vault_edit",
                "source_ref": "conv-123:turn-45" or "journal/2026-04-11.md",
                "content": "<the actual text>",
                "when": <iso8601 string>,  # optional, defaults to now
            }

        The handler walks each unit, sends it to the LLM with the
        memory-dream-light skill prompt, parses the structured response,
        and writes the resulting hippocampal triples through
        ``graph.add_triple`` with ``system_layer="hippocampal"``,
        ``episode_id`` set, and ``situational_context`` populated.

        Returns a result dict with counts and any errors. Never raises.
        """
        async with self._phase_lock:
            return await self._run_light_inner(recent_units)

    async def _run_light_inner(self, recent_units: list[dict]) -> dict:
        """Light dream body — caller holds ``_phase_lock``."""
        result = _empty_result(PHASE_LIGHT)
        if not recent_units:
            result["skipped_reason"] = "no_input"
            return result
        # Rule 20 (2026-08-23): ``triples_written`` counts every add_triple
        # that returned an id — INCLUDING dedup merges onto an existing row
        # (the dedup ceiling bumps encounter_count instead of adding a row).
        # "17 hippocampal triples" therefore over-reads as 17 new rows; the
        # live check that found the cross-process id collision was nearly
        # misled by it. Report NEW rows separately, measured from the graph.
        _rows_before = getattr(self._graph, "triple_count", None)

        schedule = load_phase_schedule(self._skill_loader, PHASE_LIGHT)
        result["skill_loaded"] = bool(schedule)
        max_episodes = int(schedule.get("max_episodes_per_run", 30) or 30)
        if max_episodes > 0 and len(recent_units) > max_episodes:
            log.info(
                "dream-light: capping %d input units to %d (per skill config)",
                len(recent_units), max_episodes,
            )
            recent_units = recent_units[:max_episodes]
        result["input_units"] = len(recent_units)
        result["model_tier"] = schedule.get("model_tier", "fast")

        if self._llm is None:
            # No LLM available — record the empty pass and exit cleanly.
            # The cron will retry next cycle when (hopefully) the LLM
            # is back. Work queue handles persistent failure.
            result["skipped_reason"] = "no_llm_available"
            self._emit_activity("light_dream_skipped", "No LLM available", result)
            return result

        started = datetime.now(UTC)
        try:
            # Pre-filter idempotency at the batch boundary. Same check
            # ``_process_light_unit`` does per-unit, lifted up so the batch
            # path doesn't pay for already-processed units AND so the
            # fallback per-unit path is only invoked for genuinely-new ones.
            eligible: list[dict] = []
            gated_excluded = 0
            already_processed = 0
            for unit in recent_units:
                # Privacy gate (§9.12): a unit whose source file is under a
                # gated directory must not reach the cloud LLM. Strip any
                # ``#section`` suffix off the source_ref to get the path.
                # No-op in local mode (is_gated_for_cloud returns False).
                _sref = str(unit.get("source_ref") or "")
                _spath = _sref.split("#", 1)[0]
                if _spath and self._is_gated_for_cloud(_spath):
                    gated_excluded += 1
                    continue
                norm = self._normalize_light_unit(unit)
                if self._graph.triples_by_episode(norm["episode_id"]):
                    already_processed += 1
                    log.debug(
                        "dream-light: episode %s already processed, skipping",
                        norm["episode_id"],
                    )
                    continue
                # Carry the deterministic episode_id forward so the writer
                # can use it as the fallback if the LLM doesn't echo its own.
                merged = dict(unit)
                merged["_episode_id"] = norm["episode_id"]
                eligible.append(merged)

            if gated_excluded:
                # Rule 20: report withheld units honestly rather than letting
                # the input count silently over-report what the LLM saw.
                result["gated_excluded"] = gated_excluded
            # Same rule for the dedup gate: "0 written" from already-seen
            # episodes is HEALTHY and must be distinguishable from a dead
            # extraction (the 2026-08-21 yield investigation's whole point).
            result["already_processed"] = already_processed
            result["eligible_units"] = len(eligible)

            if not eligible:
                result["skipped_reason"] = (
                    "all_gated" if gated_excluded else "all_units_already_processed"
                )
            else:
                # Try batch path first — ONE LLM call for N units. None
                # signals "use per-unit fallback"; empty-but-keyed dict
                # signals "LLM ran, produced no episodes" (legitimate, no
                # fallback needed).
                batch_result = await self.batch_run_light_episodes(
                    eligible, schedule
                )
                if batch_result is None:
                    # Batch path failed — fall back to per-unit calls so
                    # no unit is silently dropped. Each per-unit call has
                    # its own LLM round-trip + activity event on failure.
                    log.info(
                        "dream-light: batch path unavailable; falling back to "
                        "per-unit extraction for %d units",
                        len(eligible),
                    )
                    for unit in eligible:
                        result["triples_written"] += (
                            await self._process_light_unit(unit, schedule)
                        )
                else:
                    # Write episodes per source_ref. The pre-built skeleton
                    # guarantees every input source_ref is keyed (with
                    # possibly-empty list), so we iterate the eligible
                    # input set rather than the batch result keys.
                    for unit in eligible:
                        source_ref = str(unit.get("source_ref", ""))
                        fallback_ep = unit.get("_episode_id", "")
                        episodes = batch_result.get(source_ref, []) or []
                        for ep in episodes:
                            if not isinstance(ep, dict):
                                continue
                            result["triples_written"] += (
                                self._write_light_episode(
                                    ep, fallback_ep, schedule,
                                    source_gated=self._is_under_gated_dir(source_ref.split("#", 1)[0]),
                                )
                            )
            result["duration_ms"] = int(
                (datetime.now(UTC) - started).total_seconds() * 1000
            )
        except TerminalProviderRejection as exc:
            # The batch call (or the first per-unit fallback) was rejected
            # for a reason that will not change. Do not fan the same call
            # out across the remaining units.
            result["success"] = False
            result["skipped_reason"] = "provider_rejected"
            result["error"] = exc.reason
            self._emit_activity(
                "light_dream_provider_rejected",
                "Dream skipped — the model provider rejected the request: "
                + exc.reason,
                result,
                importance="high",
            )
        except Exception as exc:  # pragma: no cover — defensive net
            log.exception("dream-light: top-level handler crashed")
            result["success"] = False
            result["error"] = repr(exc)

        _rows_after = getattr(self._graph, "triple_count", None)
        if isinstance(_rows_before, int) and isinstance(_rows_after, int):
            result["new_rows"] = max(0, _rows_after - _rows_before)

        # Persist the accumulated hippocampal triples + any new entities
        # the LLM introduced. ``add_triple`` only marks the graph dirty;
        # without this save the dream's work evaporates at process exit.
        if result["triples_written"] > 0:
            try:
                await asyncio.to_thread(self._graph.save)
            except Exception:
                log.exception("dream-light: graph.save() failed")

        self._emit_activity(
            "light_dream_completed",
            f"Captured {result['triples_written']} hippocampal triples"
            + (f" ({result['new_rows']} new rows)" if "new_rows" in result else "")
            + f" from {result['input_units']} units",
            result,
        )
        await asyncio.to_thread(self._write_dream_file, PHASE_LIGHT, result)
        return result

    async def run_deep(self, hippocampal_triples: list[dict]) -> dict:
        """Deep dream — extract neocortical patterns from hippocampal input.

        ``hippocampal_triples`` is the set of hippocampal triples from the
        deep phase's lookback window (default 24h). The handler groups them
        by episode_id, sends them to the LLM with the memory-dream-deep skill
        prompt, parses the structured response, and writes the resulting
        neocortical triples with explicit ``justified_by`` chains pointing
        back to the source hippocampal triple ids.

        Contradictions surfaced by the LLM are NOT auto-resolved — they're
        recorded as high-importance events for user review.

        Returns a result dict; never raises.
        """
        async with self._phase_lock:
            return await self._run_deep_inner(hippocampal_triples)

    async def _run_deep_inner(self, hippocampal_triples: list[dict]) -> dict:
        """Deep dream body — caller holds ``_phase_lock``."""
        result = _empty_result(PHASE_DEEP)
        hippocampal_triples, _withheld, self._run_inputs_gated = self._sift_gated_facts(hippocampal_triples)
        if _withheld:
            result["gated_excluded"] = _withheld
        if not hippocampal_triples:
            result["skipped_reason"] = "only_gated_input" if _withheld else "no_hippocampal_input"
            return result

        schedule = load_phase_schedule(self._skill_loader, PHASE_DEEP)
        result["skill_loaded"] = bool(schedule)
        result["input_units"] = len(hippocampal_triples)
        result["model_tier"] = schedule.get("model_tier", "capable")

        if self._llm is None:
            result["skipped_reason"] = "no_llm_available"
            self._emit_activity("deep_dream_skipped", "No LLM available", result)
            return result

        started = datetime.now(UTC)
        parsed = None
        try:
            parsed = await self._call_dream_llm(
                phase=PHASE_DEEP,
                schedule=schedule,
                payload=self._serialize_hippocampal_input(hippocampal_triples),
            )
            if parsed is None:
                result["skipped_reason"] = "llm_no_parseable_output"
                self._emit_activity(
                    "deep_dream_no_output",
                    "LLM returned no parseable JSON",
                    result,
                    importance="high",
                )
                return result

            written = self._write_deep_outputs(parsed, schedule)
            result["triples_written"] = written["neocortical_triples"]
            result["predictions_validated"] = written["predictions_validated"]
            result["contradictions_surfaced"] = written["contradictions_surfaced"]
            result["dropped_related_to"] = written.get("dropped_related_to", 0)
            # E4: drain + validate the pending-prediction loop from the daily
            # deep cycle (the intended "daily" owner). Self-contained — its own
            # try/except inside, so a prediction hiccup never fails the phase.
            await self._run_prediction_maintenance(result, schedule, hippocampal_triples)
            result["duration_ms"] = int(
                (datetime.now(UTC) - started).total_seconds() * 1000
            )
        except TerminalProviderRejection as exc:
            result["success"] = False
            result["skipped_reason"] = "provider_rejected"
            result["error"] = exc.reason
            self._emit_activity(
                "deep_dream_provider_rejected",
                "Dream skipped — the model provider rejected the request: "
                + exc.reason,
                result,
                importance="high",
            )
            return result
        except Exception as exc:  # pragma: no cover — defensive net
            log.exception("dream-deep: top-level handler crashed")
            result["success"] = False
            result["error"] = repr(exc)

        # Same reason as light dream: persist the dirty graph now.
        if result["triples_written"] > 0 or result.get("contradictions_surfaced", 0) > 0:
            try:
                await asyncio.to_thread(self._graph.save)
            except Exception:
                log.exception("dream-deep: graph.save() failed")

        self._emit_activity(
            "deep_dream_completed",
            f"Wrote {result['triples_written']} neocortical patterns; surfaced "
            f"{result['contradictions_surfaced']} contradictions; dropped "
            f"{result['dropped_related_to']} related_to co-occurrence edge(s)",
            result,
            # Keep the "dream ran" signal at medium; escalate to high when the
            # model keeps falling back to co-occurrence instead of extracting
            # real patterns — the signal SkillSchool / the user acts on to tune
            # the deep-dream skill (escalate tier, sharpen the prose rule).
            importance="high" if result["dropped_related_to"] >= 5 else "medium",
        )
        # Pass the parsed neocortical triples to the file writer
        neo_triples = parsed.get("neocortical_triples", []) if isinstance(parsed, dict) else []
        await asyncio.to_thread(
            self._write_dream_file, PHASE_DEEP, result,
            neocortical_triples=neo_triples,
        )
        # Record prediction accuracy snapshot for the trend chart (UI-7).
        # One line appended to memory/predictions-history.jsonl per deep
        # dream cycle. The file grows at most 365 lines/year (one per day).
        await asyncio.to_thread(self._append_prediction_history)
        return result

    async def run_rem(self, neocortical_window: list[dict]) -> dict:
        """REM dream — cross-week patterns + counterfactual extraction.

        ``neocortical_window`` is the set of neocortical triples from the
        REM phase's lookback window (default 7 days). The handler sends
        them to the LLM with the memory-dream-rem skill prompt, parses
        the structured response, and:

          - Writes new neocortical triples for cross-week patterns
            (justified by the source neocortical triple ids).
          - Moves rejected hypotheses to the counterfactual layer
            (system_layer="counterfactual",
             epistemic_status="rejected_hypothesis"), preserving the
            defeating evidence in the situational_context.
          - Marks fully-consolidated old hippocampal episodes as
            superseded so their detail can decay naturally.

        Returns a result dict; never raises.
        """
        async with self._phase_lock:
            return await self._run_rem_inner(neocortical_window)

    async def _run_rem_inner(self, neocortical_window: list[dict]) -> dict:
        """REM dream body — caller holds ``_phase_lock``."""
        result = _empty_result(PHASE_REM)
        diagnostics = result["rem_diagnostics"] = _empty_rem_diagnostics()
        neocortical_window, _withheld, self._run_inputs_gated = self._sift_gated_facts(neocortical_window)
        if _withheld:
            result["gated_excluded"] = _withheld
        if not neocortical_window:
            result["skipped_reason"] = "only_gated_input" if _withheld else "no_neocortical_input"
            diagnostics["outcome"] = "no_input"
            self._emit_activity("rem_dream_skipped", "No neocortical input", result)
            return result

        schedule = load_phase_schedule(self._skill_loader, PHASE_REM)
        result["skill_loaded"] = bool(schedule)
        result["input_units"] = len(neocortical_window)
        result["model_tier"] = schedule.get("model_tier", "reasoning")

        started = datetime.now(UTC)
        lookback_days = int(schedule.get("lookback_days", 7) or 7)
        window_cutoff = (
            datetime.now(UTC) - timedelta(days=lookback_days)
        ).strftime("%Y-%m-%d")
        for triple in neocortical_window:
            date = str(triple.get("source_date") or "")
            key = ("undated_inputs" if not date else "recent_evidence_inputs"
                   if date >= window_cutoff else "standing_belief_inputs")
            diagnostics[key] += 1
            if triple.get("authority") not in (None, "explicit"):
                diagnostics["eligible_non_explicit_inputs"] += 1
        episode_candidates: list[dict] | None = None
        if bool(schedule.get("consolidate_old_episodes", True)):
            episode_candidates = gather_hippocampal_episodes(
                self._graph,
                older_than_days=int(
                    schedule.get("consolidate_episodes_older_than_days", 14) or 14
                ),
            )
        diagnostics["episode_candidates"] = len(episode_candidates or [])
        if self._llm is None:
            result["skipped_reason"] = "no_llm_available"
            diagnostics["outcome"] = "no_llm"
            self._emit_activity("rem_dream_skipped", "No LLM available", result)
            return result
        parsed = None
        written: dict = {}
        try:
            parsed = await self._call_dream_llm(
                phase=PHASE_REM,
                schedule=schedule,
                payload=self._serialize_neocortical_input(
                    neocortical_window,
                    window_cutoff=window_cutoff,
                    hippocampal_episodes=episode_candidates,
                ),
            )
            if parsed is None:
                result["skipped_reason"] = "llm_no_parseable_output"
                diagnostics["outcome"] = "no_parseable_output"
                self._emit_activity(
                    "rem_dream_no_output",
                    "LLM returned no parseable JSON",
                    result,
                    importance="high",
                )
                return result

            written = self._write_rem_outputs(parsed, schedule, diagnostics=diagnostics)
            result["triples_written"] = written["neocortical_triples_added"]
            result["rejected_hypotheses"] = written["rejected_hypotheses"]
            result["episodes_consolidated"] = written["episodes_consolidated"]
            result["dropped_related_to"] = written.get("dropped_related_to", 0)
            result["duration_ms"] = int(
                (datetime.now(UTC) - started).total_seconds() * 1000
            )
        except TerminalProviderRejection as exc:
            result["success"] = False
            result["skipped_reason"] = "provider_rejected"
            result["error"] = exc.reason
            diagnostics["outcome"] = "provider_rejected"
            self._emit_activity(
                "rem_dream_provider_rejected",
                "Dream skipped — the model provider rejected the request: "
                + exc.reason,
                result,
                importance="high",
            )
            return result
        except Exception as exc:  # pragma: no cover — defensive net
            log.exception("dream-rem: top-level handler crashed")
            result["success"] = False
            result["error"] = repr(exc)
            diagnostics["outcome"] = "handler_failed"

        # Persist any new normative patterns, rejected-hypothesis moves,
        # and episode consolidation mutations. See _run_light_inner for
        # the full rationale.
        if (
            result["triples_written"] > 0
            or result.get("rejected_hypotheses", 0) > 0
            or result.get("episodes_consolidated", 0) > 0
            or diagnostics["explicit_beliefs_contested"] > 0
        ):
            try:
                await asyncio.to_thread(self._graph.save)
            except Exception as exc:
                log.exception("dream-rem: graph.save() failed")
                result["success"] = False
                result["error"] = repr(exc)
                diagnostics["outcome"] = "persistence_failed"

        self._emit_activity(
            "rem_dream_completed",
            f"Added {result['triples_written']} normative patterns; rejected "
            f"{result['rejected_hypotheses']} hypotheses; consolidated "
            f"{result['episodes_consolidated']} episodes; dropped "
            f"{result['dropped_related_to']} related_to edge(s); "
            f"outcome={diagnostics['outcome']}",
            result,
            importance="high" if result["dropped_related_to"] >= 5 else "medium",
        )
        # The model's proposals include refused/explicit targets. Only actual
        # applied rejections belong under the report's "Hypotheses Rejected".
        rej_list = written.get("applied_rejections", [])
        await asyncio.to_thread(
            self._write_dream_file, PHASE_REM, result, rejected=rej_list,
        )
        return result

    # ── Per-unit processing helpers ────────────────────────────────────────

    def _normalize_light_unit(self, unit: dict) -> dict:
        """Extract canonical fields from a light-dream input unit.

        Returns a dict with ``source_ref``, ``content``, ``when`` (datetime),
        ``episode_id`` (deterministic from source_ref + when), ``source_unit``,
        and optional ``user_name``. Lifted from ``_process_light_unit`` so
        both single-unit and batch paths share the same normalization shape.
        """
        source_ref = str(unit.get("source_ref", ""))
        content = str(unit.get("content", ""))
        when_iso = unit.get("when")
        if when_iso:
            try:
                when = datetime.fromisoformat(str(when_iso).replace("Z", "+00:00"))
            except (ValueError, TypeError):
                when = datetime.now(UTC)
        else:
            when = datetime.now(UTC)
        return {
            "source_ref": source_ref,
            "content": content,
            "when": when,
            "episode_id": make_episode_id(source_ref, when),
            "source_unit": unit.get("source_unit", "chat_turn"),
            "user_name": unit.get("user_name"),
        }

    async def _process_light_unit(self, unit: dict, schedule: dict) -> int:
        """Process one chat turn / journal entry / vault edit into hippocampal
        triples. Returns the number of triples written for this unit."""
        norm = self._normalize_light_unit(unit)
        source_ref = norm["source_ref"]
        episode_id = norm["episode_id"]

        # Check idempotency: if any triple already exists with this
        # episode_id, the unit was already processed. Skip cleanly.
        if self._graph.triples_by_episode(episode_id):
            log.debug("dream-light: episode %s already processed, skipping", episode_id)
            return 0

        payload_obj = {
            "source_unit": norm["source_unit"],
            "source_ref": source_ref,
            "content": norm["content"],
            "when": norm["when"].isoformat(),
        }
        # Pass along the canonical user name when the caller tagged this
        # unit — the skill prompt uses it to resolve first-person
        # pronouns ("I", "me", "my") to a registered entity.
        if norm["user_name"]:
            payload_obj["user_name"] = norm["user_name"]
        parsed = await self._call_dream_llm(
            phase=PHASE_LIGHT,
            schedule=schedule,
            payload=json.dumps(payload_obj),
        )
        if parsed is None:
            self._emit_activity(
                "light_dream_extraction_failed",
                f"No parseable output for {source_ref}",
                {"source_ref": source_ref, "episode_id": episode_id},
                importance="medium",
            )
            return 0

        # Light dream returns a list of episode objects, a single episode
        # dict, OR the {"episodes": [...]} wrapper — the shape structured
        # outputs enforces (P2). Symmetric with the batch path's tolerance;
        # without the wrapper unwrap here, an enforced response would be
        # treated as ONE episode with no "triples" key → silent zero-write.
        if isinstance(parsed, list):
            episodes = parsed
        elif isinstance(parsed, dict):
            if "episodes" in parsed and isinstance(parsed["episodes"], list):
                episodes = parsed["episodes"]
            else:
                episodes = [parsed]
        else:
            episodes = []
        written = 0
        for ep in episodes:
            if not isinstance(ep, dict):
                continue
            written += self._write_light_episode(
                ep, episode_id, schedule,
                source_gated=self._is_under_gated_dir(str(source_ref or "").split("#", 1)[0]),
            )
        return written

    async def batch_run_light_episodes(
        self,
        units: list[dict],
        schedule: dict,
    ) -> dict[str, list[dict]] | None:
        """Run light-dream extraction across N units in ONE LLM call.

        Mirrors P2.3's ``batch_extract_triples_llm`` shape but for the
        dream-LIGHT prompt + CLS-specific episode envelope. The light-dream
        skill body is already multi-unit compatible by its own design
        ("For each unprocessed unit..." → "Return a JSON array of episode
        objects" with required ``source_ref`` field per episode). This
        primitive simply sends N unit payloads in one user message instead
        of N single-unit messages.

        Args:
            units: List of normalized unit dicts (output shape of
                ``_normalize_light_unit``) — assumed already idempotency-
                filtered by the caller. Caller MUST drop already-processed
                units before invoking this primitive.
            schedule: Light-dream schedule dict (from ``load_phase_schedule``).

        Returns:
            ``dict[source_ref -> list[parsed episode dicts]]`` on success.
            Pre-filled with every input ``source_ref`` as an empty list so
            callers can distinguish "no episodes from this unit" from
            "unit wasn't in input". On any failure (no LLM, no parseable
            output, exception during call), returns ``None`` so the caller
            can fall back to per-unit calls. Empty input returns ``{}``.

        Architectural cuts:
            - Single LLM call sends a JSON array of unit payloads. Each
              payload carries source_ref so the LLM can echo it back per
              episode (the skill's documented output schema already
              includes ``source_ref`` in the episode envelope).
            - Episodes with a ``source_ref`` not in the input map are
              dropped as hallucinations (counted but silently).
            - Pre-built output skeleton: every input source_ref appears as
              a key even when the LLM produced no episodes for that unit.
            - **Conservative fallback contract**: None signals "use the
              per-unit fallback"; empty-but-keyed dict signals "LLM ran,
              produced no extractable facts for any unit" (legitimate).
              Same shape as ``batch_extract_triples_llm``.

        Honest impact: when N >= 2 (catch-up backfill, post-restart drain,
        weekly journal burst), ONE batch call replaces N sequential calls.
        Per-unit cost is dominated by LLM round-trip latency (~30-60s on
        cloud, ~5-30 min on local for capable tier); batching saves
        ~(N-1) × that on the dream-LIGHT path.
        """
        if not units:
            return {}

        if self._llm is None:
            return None

        # Build the input array + source_ref → unit lookup. Skip empty
        # source_refs / empty content (no attribution target, nothing to extract).
        id_to_unit: dict[str, dict] = {}
        payload_units: list[dict] = []
        for u in units:
            source_ref = str(u.get("source_ref", "")).strip()
            content = str(u.get("content", "")).strip()
            if not source_ref or not content:
                continue
            id_to_unit[source_ref] = u
            # Normalize ``when`` to ISO string if it's a datetime.
            when_val = u.get("when")
            if isinstance(when_val, datetime):
                when_str = when_val.isoformat()
            else:
                when_str = str(when_val) if when_val else datetime.now(UTC).isoformat()
            payload_obj = {
                "source_unit": u.get("source_unit", "chat_turn"),
                "source_ref": source_ref,
                "content": u.get("content", ""),  # preserve original text
                "when": when_str,
            }
            user_name = u.get("user_name")
            if user_name:
                payload_obj["user_name"] = user_name
            payload_units.append(payload_obj)

        if not payload_units:
            return None

        # Pre-built skeleton — every input source_ref appears even if the
        # LLM produced no episodes for that unit.
        out: dict[str, list[dict]] = {sr: [] for sr in id_to_unit}

        # Wrap in a thin batch envelope so the LLM sees the multi-unit
        # context explicitly. The dream-LIGHT skill body already documents
        # "for each unprocessed unit" + "JSON array of episode objects" as
        # output, so no skill change is required.
        payload_text = json.dumps({"batch_units": payload_units})

        try:
            parsed = await self._call_dream_llm(
                phase=PHASE_LIGHT,
                schedule=schedule,
                payload=payload_text,
            )
        except TerminalProviderRejection:
            raise
        except Exception:  # pragma: no cover — defensive net
            log.exception("dream-light batch: LLM call raised")
            return None

        if parsed is None:
            return None

        # Light dream returns a JSON array of episode objects. Some small
        # local models may return a single object wrapped in a dict — handle
        # both shapes.
        episodes: list[Any]
        if isinstance(parsed, list):
            episodes = parsed
        elif isinstance(parsed, dict):
            # Could be a single episode, or a wrapper like {"episodes": [...]}.
            if "episodes" in parsed and isinstance(parsed["episodes"], list):
                episodes = parsed["episodes"]
            else:
                episodes = [parsed]
        else:
            return None

        # When the batch contains exactly ONE unit, an episode missing
        # ``source_ref`` is unambiguously for that unit — the skill body
        # documents source_ref as part of the output schema but small
        # local models sometimes omit it. The old single-unit path was
        # tolerant via the deterministic fallback episode_id; preserve
        # that behavior for the N=1 batch case. For N>1, missing source_ref
        # IS ambiguous and we drop the episode.
        only_unit_ref = (
            next(iter(id_to_unit)) if len(id_to_unit) == 1 else None
        )

        for ep in episodes:
            if not isinstance(ep, dict):
                continue
            source_ref = ep.get("source_ref")
            if not isinstance(source_ref, str) or not source_ref:
                if only_unit_ref is not None:
                    out[only_unit_ref].append(ep)
                # else: ambiguous — drop silently
                continue
            if source_ref not in id_to_unit:
                # Hallucinated source_ref — LLM emitted an episode tagged
                # with an id we didn't send. Drop silently.
                continue
            out[source_ref].append(ep)

        return out

    def _write_light_episode(
        self, ep: dict, fallback_episode_id: str, schedule: dict,
        *, source_gated: bool = False,
    ) -> int:
        """Write all triples in one light-dream episode object to the graph.

        Each triple gets ``system_layer="hippocampal"``, the episode_id,
        and the situational_context + affective_weight from the episode
        envelope. Returns the count of triples successfully written."""
        # THE ENGINE OWNS EPISODE IDENTITY (2026-08-23). ``fallback_episode_id``
        # is the deterministic id (``make_episode_id(source_ref, when)``) the
        # consumer computed for this unit — and it is what the idempotency gate
        # (``triples_by_episode``) checks before the next run re-extracts the
        # unit. The LLM's own ``episode_id`` (the skill prompt asks it to mint
        # "ep-<iso>-<hash>") was preferred here, and it is a free-form string
        # that differed on every run (seconds kept, hash invented): measured
        # live, a 43-turn window reported "0 already processed" with 12 of
        # those turns' rows on disk, so every 6h cron run re-extracted its
        # whole 12h window. The model's value is a presentation detail; only
        # when the engine has no id of its own (direct callers) does it count.
        episode_id = fallback_episode_id or str(ep.get("episode_id") or "")
        _echo = ep.get("episode_id")
        if fallback_episode_id and _echo and str(_echo) != fallback_episode_id:
            log.debug(
                "dream-light: LLM echoed episode_id %r; stamping deterministic %s",
                _echo, fallback_episode_id,
            )
        situational = ep.get("situational_context") or {}
        if not isinstance(situational, dict):
            situational = {}
        try:
            affective = float(ep.get("affective_weight", 0.0))
        except (TypeError, ValueError):
            affective = 0.0
        affective = max(0.0, min(1.0, affective))

        triples = ep.get("triples")
        if not isinstance(triples, list):
            return 0

        # Enforce the documented "drop the triple before falling back to
        # related_to" rule in CODE (2026-06-08). The light-dream skill prompt
        # already instructs it, but the LLM doesn't always comply — producing
        # the co-occurrence FLOOD where the user gets attached to every proper
        # noun in a buffer via the catch-all ``related_to`` (the source of the
        # "weird connections"). A hippocampal episode's value is its REAL
        # relationships (who_was_present, mood, etc.), never a bag of
        # ``related_to`` edges. Config-gated (default on) so a vault can opt
        # back into the noisy behavior via the schedule YAML.
        drop_related_to = bool(schedule.get("drop_related_to_fallback", True))

        written = 0
        dropped_related = 0
        for t in triples:
            if not isinstance(t, dict):
                continue
            subject = t.get("subject")
            predicate = _chosen_predicate(t)
            obj = t.get("object")
            if not subject or not predicate or obj is None:
                continue
            if drop_related_to and str(predicate).strip().lower() == "related_to":
                dropped_related += 1
                continue
            try:
                tid = self._graph.add_triple(
                    subject=str(subject),
                    predicate=str(predicate),
                    obj=str(obj),
                    subject_type=str(t.get("subject_type", "concept")),
                    object_type=str(t.get("object_type", "concept")),
                    knowledge_type=str(t.get("knowledge_type", "episodic")),
                    epistemic_status=_clamp_dream_epistemic(t.get("epistemic_status")),
                    confidence=float(t.get("confidence", 0.7)),
                    authority="system",
                    system_layer="hippocampal",
                    episode_id=episode_id,
                    situational_context=situational,
                    affective_weight=affective,
                    source_gated=source_gated,
                )
                # A rejected write returns -1 — don't count it as written (the
                # old code inflated the episode tally with gate-rejected junk,
                # mirroring the ingest count-lie the 2026-07-06 audit flagged).
                # NB: episodic verbs ("said", "felt") legitimately normalize to
                # related_to; the write gate discounts (not drops) them, so
                # episodic richness is preserved — the receipt-field FLOOD is
                # stopped by object-coercion + Phase-2 source filtering, not by
                # hard-dropping every normalized predicate here.
                if tid is not None and tid >= 0:
                    written += 1
            except Exception:
                log.debug(
                    "dream-light: add_triple failed for %s/%s/%s",
                    subject, predicate, obj, exc_info=True,
                )

        if dropped_related:
            log.debug(
                "dream-light: dropped %d related_to co-occurrence triple(s) in episode %s",
                dropped_related, episode_id,
            )

        if schedule.get("emit_per_episode_events", False):
            self._emit_activity(
                "light_dream_captured",
                f"Captured episode {episode_id} with {written} triples",
                {
                    "episode_id": episode_id,
                    "triples": written,
                    "dropped_related_to": dropped_related,
                    "affective_weight": affective,
                    "mood": situational.get("mood"),
                },
            )
        return written

    # ── Deep / REM output writers ──────────────────────────────────────────

    def _write_deep_outputs(self, parsed: dict, schedule: dict) -> dict:
        """Write the neocortical triples + handle predictions + contradictions."""
        out = {
            "neocortical_triples": 0,
            "predictions_validated": 0,
            "contradictions_surfaced": 0,
            "justification_rejected": 0,
            "dropped_related_to": 0,
        }
        # Defensive: adversarial / malformed LLM output may parse as a JSON
        # list (or scalar) rather than a dict. The deep-dream skill body
        # documents a dict envelope, but a non-cooperative LLM CAN emit a
        # bare list. Return the empty-result shape without crashing — same
        # contract every other failure mode follows.
        if not isinstance(parsed, dict):
            return out

        # Build a map from episode_id → list of triple ids that were
        # extracted from that episode (to translate ``justified_by_episodes``
        # into triple ids) AND an id→triple lookup for the justification gate.
        ep_to_tids: dict[str, list[int]] = {}
        by_id: dict[Any, dict] = {}
        for t in self._graph._triples:  # noqa: SLF001 — engine-internal access
            by_id[t.get("id")] = t
            ep = t.get("episode_id")
            if ep:
                ep_to_tids.setdefault(ep, []).append(t.get("id"))

        # Rule 12: justification validation is strategy. Default ON — the
        # whole point is to stop the fabrication class — but a vault can flip
        # it off in schedule.yaml.
        validate = bool(schedule.get("validate_justification", True))

        # E1 (2026-07-10): engine-side related_to gate for the NEOCORTICAL
        # (semantic) layer. Unlike hippocampal/light — where episodic verbs
        # ("said"/"felt") legitimately normalize to related_to — a deep-dream
        # STATISTICAL pattern must carry a REAL predicate; a related_to here is
        # a failed extraction (the audit measured deep = 20/20 related_to,
        # 14/20 later retracted as junk). The capable-tier model ignores the
        # prose rule, so enforce it in code: drop a DIRECT related_to here
        # (before add_triple) AND pass reject_normalized_fallback=True so an
        # invented predicate that only BECOMES related_to inside add_triple
        # (the actual deep flood) is dropped too. Config-gated (Rule 12), on by
        # default. Drop-count telemetry: direct drops counted locally; the
        # normalized drops are attributed via the engine's normalized_fallback
        # rejection tally delta (disjoint — a direct related_to never reaches
        # add_triple).
        drop_related_to = bool(schedule.get("drop_related_to_fallback", True))
        _norm_before = self._graph._rejection_stats.get("normalized_fallback", 0)  # noqa: SLF001

        max_neo = int(schedule.get("max_neocortical_per_run", 30) or 30)
        new_triples = parsed.get("neocortical_triples")
        if isinstance(new_triples, list):
            for nt in new_triples[:max_neo]:
                if not isinstance(nt, dict):
                    continue
                if drop_related_to and _chosen_predicate(nt).lower() == "related_to":
                    out["dropped_related_to"] += 1
                    continue
                if validate:
                    jtids = self._resolve_justified_tids(
                        nt.get("justified_by_episodes") or [], ep_to_tids
                    )
                    if jtids and not _justification_supports(
                        nt.get("subject"),
                        nt.get("object"),
                        [by_id[j] for j in jtids if j in by_id],
                    ):
                        out["justification_rejected"] += 1
                        self._emit_activity(
                            "deep_dream_justification_rejected",
                            "Rejected fabricated neocortical triple: "
                            f"{nt.get('subject')}/{nt.get('predicate')}/{nt.get('object')} "
                            f"— {len(jtids)} cited episode(s) mention neither endpoint",
                            {
                                "subject": nt.get("subject"),
                                "predicate": nt.get("predicate"),
                                "object": nt.get("object"),
                                "cited_triple_count": len(jtids),
                                "rationale": nt.get("rationale", ""),
                            },
                            importance="high",
                        )
                        continue
                tid = self._add_neocortical_triple(
                    nt, ep_to_tids, reject_related_to=drop_related_to
                )
                # Count only a REAL write — add_triple returns -1 on a
                # gate rejection (incl. the normalized-fallback drop), and the
                # old `tid is not None` check inflated the tally with those
                # (the count-lie the 2026-07-06 audit flagged for ingest).
                if tid is not None and tid >= 0:
                    out["neocortical_triples"] += 1
        # Attribute the invented-predicate → related_to drops add_triple made.
        out["dropped_related_to"] += max(
            0,
            self._graph._rejection_stats.get("normalized_fallback", 0) - _norm_before,  # noqa: SLF001
        )

        validations = parsed.get("predictions_validated")
        if isinstance(validations, list):
            for v in validations:
                if not isinstance(v, dict):
                    continue
                if self._apply_prediction_validation(v):
                    out["predictions_validated"] += 1

        contradictions = parsed.get("contradictions_surfaced")
        if isinstance(contradictions, list):
            for c in contradictions:
                if not isinstance(c, dict):
                    continue
                self._surface_contradiction(c)
                out["contradictions_surfaced"] += 1

        return out

    @staticmethod
    def _resolve_justified_tids(
        justifying_episodes: list, ep_to_tids: dict[str, list[int]]
    ) -> list[int]:
        """Translate ``justified_by_episodes`` (episode_id strings) into the
        triple ids extracted from those episodes. Shared by the justification
        gate and ``_add_neocortical_triple`` so both resolve identically."""
        out: list[int] = []
        for ep in justifying_episodes:
            if isinstance(ep, str):
                out.extend(ep_to_tids.get(ep, []))
        return out

    def _add_neocortical_triple(
        self, nt: dict, ep_to_tids: dict[str, list[int]],
        *, reject_related_to: bool = False,
    ) -> int | None:
        """Write one neocortical triple with justified_by translated from
        episode_ids to triple ids. Returns the triple id, ``-1`` if the write
        gate rejected it, or None on validation failure.

        ``reject_related_to`` (E1): pass through as ``reject_normalized_fallback``
        so an invented predicate that normalizes to ``related_to`` is dropped —
        the neocortical layer must carry real predicates."""
        subject = nt.get("subject")
        predicate = _chosen_predicate(nt)
        obj = nt.get("object")
        if not subject or not predicate or obj is None:
            return None

        justified_tids = self._resolve_justified_tids(
            nt.get("justified_by_episodes") or [], ep_to_tids
        )
        # E6: the durable provenance is the EPISODE-ID STRINGS the LLM cited
        # (validated against the episodes that actually exist this run) —
        # hippocampal triples decay on a ~14-day half-life and the repair
        # sweep then prunes their ids out of ``justified_by``, erasing the
        # audit trail. The strings have no FK to break, so "derived from
        # episodes X, Y" survives the decay.
        cited_episodes: list[str] = []
        for ep in nt.get("justified_by_episodes") or []:
            if isinstance(ep, str) and ep in ep_to_tids and ep not in cited_episodes:
                cited_episodes.append(ep)

        try:
            tid = self._graph.add_triple(
                subject=str(subject),
                predicate=str(predicate),
                obj=str(obj),
                subject_type=str(nt.get("subject_type", "concept")),
                object_type=str(nt.get("object_type", "concept")),
                knowledge_type=str(nt.get("knowledge_type", "declarative")),
                epistemic_status=_clamp_dream_epistemic(nt.get("epistemic_status")),
                confidence=float(nt.get("confidence", 0.75)),
                authority="system",
                system_layer="neocortical",
                reject_normalized_fallback=reject_related_to,
                source_gated=bool(getattr(self, "_run_inputs_gated", False)),
            )
            # Backfill justified_by post-construction (the constructor
            # initializes it to []). The deep dream contract is that
            # every neocortical triple has at least 2 hippocampal sources.
            # E6 gate: ep_to_tids ids are real by construction, but a
            # twice-cited episode used to double-count the 0.95^len weight
            # penalty — validate_justified_by dedups + drops self-refs.
            valid_ids = {t.get("id") for t in self._graph._triples}  # noqa: SLF001
            for t in self._graph._triples:  # noqa: SLF001
                if t.get("id") == tid:
                    t["justified_by"] = validate_justified_by(
                        justified_tids, valid_ids=valid_ids, self_id=tid,
                    )
                    if cited_episodes:
                        t["justified_by_episodes"] = cited_episodes
                    if "rationale" in nt:
                        t.setdefault("notes", []).append(str(nt["rationale"]))
                    break
            return tid
        except Exception:
            log.debug("dream-deep: add_triple failed for %s/%s/%s", subject, predicate, obj, exc_info=True)
            return None

    def _apply_prediction_validation(self, v: dict) -> bool:
        """Mark a triple's prediction_outcome based on what actually happened."""
        try:
            tid = int(v.get("triple_id_predicted"))
        except (TypeError, ValueError):
            return False
        outcome = v.get("outcome")
        if outcome not in ("confirmed", "surprising"):
            return False
        for t in self._graph._triples:  # noqa: SLF001
            if t.get("id") == tid:
                t["prediction_outcome"] = outcome
                if outcome == "confirmed":
                    t["confidence"] = min(1.0, float(t.get("confidence", 0.5)) + 0.05)
                    t["last_verified"] = datetime.now(UTC).isoformat()
                else:
                    t["epistemic_status"] = "uncertain"
                return True
        return False

    def _surface_contradiction(self, c: dict) -> None:
        """Record a contested fact for user review. Does NOT auto-supersede."""
        existing_id = c.get("existing_triple_id")
        # Mark the existing triple as contested
        for t in self._graph._triples:  # noqa: SLF001
            if t.get("id") == existing_id:
                t["epistemic_status"] = "contested"
                break
        self._emit_activity(
            "deep_dream_contradiction_surfaced",
            f"Conflicting fact for review: {c.get('extracted_subject')}/{c.get('extracted_predicate')}/{c.get('extracted_object')}",
            c,
            importance="high",
        )

    def _write_rem_outputs(
        self, parsed: dict, schedule: dict, *, diagnostics: dict | None = None,
    ) -> dict:
        """Write REM-phase outputs: new neocortical patterns, rejected
        hypotheses to counterfactual layer, consolidated episodes."""
        out = {
            "neocortical_triples_added": 0,
            "rejected_hypotheses": 0,
            "episodes_consolidated": 0,
            "justification_rejected": 0,
            "dropped_related_to": 0,
            "applied_rejections": [],
        }
        diagnostics = diagnostics if diagnostics is not None else _empty_rem_diagnostics()
        out["rem_diagnostics"] = diagnostics
        # Defensive: adversarial / malformed LLM output may parse as a JSON
        # list (or scalar). The REM-dream skill body documents a dict
        # envelope; a non-cooperative LLM CAN emit a bare list. Return the
        # empty-result shape without crashing — same contract every other
        # failure mode follows.
        if not isinstance(parsed, dict):
            diagnostics["outcome"] = "invalid_output"
            diagnostics["invalid_output_fields"] = ["envelope"]
            return out

        for field, count in (
            ("neocortical_triples_added", "proposed_patterns"),
            ("hypotheses_rejected", "proposed_rejections"),
            ("episodes_consolidated", "proposed_consolidations"),
        ):
            if isinstance(parsed.get(field), list):
                diagnostics[count] = len(parsed[field])
            else:
                diagnostics["invalid_output_fields"].append(field)

        max_neo = int(schedule.get("max_neocortical_per_run", 15) or 15)
        max_rej = int(schedule.get("max_rejections_per_run", 10) or 10)
        # 2026-08-23: these three schedule knobs existed since Phase 6 with
        # ZERO readers (dead substrate). They are now the enforcement, not
        # the documentation: min evidence per rejection, whether episode
        # consolidation runs at all, and how old an episode must be.
        min_evidence = int(schedule.get("min_evidence_for_rejection", 3) or 3)
        consolidate_enabled = bool(schedule.get("consolidate_old_episodes", True))
        consolidate_age_days = int(
            schedule.get("consolidate_episodes_older_than_days", 14) or 14
        )
        validate = bool(schedule.get("validate_justification", True))
        # E1: same neocortical related_to gate as deep dream — REM writes
        # cross-week SEMANTIC patterns, so a related_to is a failed extraction,
        # never legitimate episodic capture. Direct + normalized, config-gated.
        drop_related_to = bool(schedule.get("drop_related_to_fallback", True))
        _norm_before = self._graph._rejection_stats.get("normalized_fallback", 0)  # noqa: SLF001

        # id→triple lookup for the justification gate. REM cites neocortical
        # triple IDs directly (not episode_ids), so the cited triples ARE the
        # evidence.
        by_id: dict[Any, dict] = {t.get("id"): t for t in self._graph._triples}  # noqa: SLF001

        new_neo = parsed.get("neocortical_triples_added")
        if isinstance(new_neo, list):
            if len(new_neo) > max_neo:
                diagnostics["pattern_refusals"]["run_limit"] = len(new_neo) - max_neo
            for nt in new_neo[:max_neo]:
                if not isinstance(nt, dict):
                    _count_reason(diagnostics["pattern_refusals"], "invalid_proposal")
                    continue
                if drop_related_to and _chosen_predicate(nt).lower() == "related_to":
                    out["dropped_related_to"] += 1
                    _count_reason(diagnostics["pattern_refusals"], "related_to")
                    continue
                raw_ids = nt.get("justified_by_neocortical_ids") or []
                if not isinstance(raw_ids, list):
                    _count_reason(diagnostics["pattern_refusals"], "invalid_justification")
                    continue
                if validate:
                    jids = [
                        int(x)
                        for x in raw_ids
                        if isinstance(x, (int, str)) and str(x).isdigit()
                    ]
                    if jids and not _justification_supports(
                        nt.get("subject"),
                        nt.get("object"),
                        [by_id[j] for j in jids if j in by_id],
                    ):
                        out["justification_rejected"] += 1
                        _count_reason(diagnostics["pattern_refusals"], "unsupported_justification")
                        self._emit_activity(
                            "rem_dream_justification_rejected",
                            "Rejected fabricated REM neocortical triple: "
                            f"{nt.get('subject')}/{nt.get('predicate')}/{nt.get('object')} "
                            f"— {len(jids)} cited triple(s) mention neither endpoint",
                            {
                                "subject": nt.get("subject"),
                                "predicate": nt.get("predicate"),
                                "object": nt.get("object"),
                                "cited_triple_count": len(jids),
                                "rationale": nt.get("rationale", ""),
                            },
                            importance="high",
                        )
                        continue
                tid = self._add_rem_neocortical(nt, reject_related_to=drop_related_to)
                if tid is not None and tid >= 0:  # count-lie fix (see deep)
                    out["neocortical_triples_added"] += 1
                else:
                    _count_reason(diagnostics["pattern_refusals"], "write_refused")
        # Attribute the invented-predicate → related_to drops add_triple made.
        out["dropped_related_to"] += max(
            0,
            self._graph._rejection_stats.get("normalized_fallback", 0) - _norm_before,  # noqa: SLF001
        )

        rejections = parsed.get("hypotheses_rejected")
        if isinstance(rejections, list):
            diagnostics["rejections_limited"] = max(0, len(rejections) - max_rej)
            for r in rejections[:max_rej]:
                diagnostics["evaluated_rejections"] += 1
                verdict = self._reject_hypothesis_outcome(
                    r, reject_related_to=drop_related_to, min_evidence=min_evidence,
                )
                if verdict.applied:
                    out["rejected_hypotheses"] += 1
                    out["applied_rejections"].append(r)
                else:
                    _count_reason(diagnostics["refused_rejections"], verdict.reason)
                diagnostics["explicit_beliefs_contested"] += int(verdict.contested)

        consolidations = parsed.get("episodes_consolidated")
        if consolidate_enabled and isinstance(consolidations, list):
            for c in consolidations:
                if not isinstance(c, dict):
                    diagnostics["consolidation_refusals"] += 1
                    continue
                if self._consolidate_episode(c, older_than_days=consolidate_age_days):
                    out["episodes_consolidated"] += 1
                else:
                    diagnostics["consolidation_refusals"] += 1
        elif isinstance(consolidations, list):
            diagnostics["consolidation_refusals"] = len(consolidations)

        if diagnostics["invalid_output_fields"]:
            diagnostics["outcome"] = "invalid_output"
        elif not any(diagnostics[key] for key in (
            "proposed_patterns", "proposed_rejections", "proposed_consolidations",
        )):
            diagnostics["outcome"] = "empty_proposals"
        elif any(out[key] for key in (
            "neocortical_triples_added", "rejected_hypotheses", "episodes_consolidated",
        )):
            diagnostics["outcome"] = "applied"
        else:
            diagnostics["outcome"] = "all_proposals_refused"

        return out

    def _add_rem_neocortical(
        self, nt: dict, *, reject_related_to: bool = False,
    ) -> int | None:
        """Write a REM-phase neocortical triple with justification chains.

        ``reject_related_to`` (E1) → ``reject_normalized_fallback``: drop an
        invented predicate that normalizes to ``related_to`` (semantic layer)."""
        subject = nt.get("subject")
        predicate = _chosen_predicate(nt)
        obj = nt.get("object")
        if not subject or not predicate or obj is None:
            return None
        # Drop a DIRECT related_to before it reaches the graph (mirrors the
        # deep-dream writer-loop gate; covers the _reject_hypothesis
        # replacement-triple path too).
        if reject_related_to and str(predicate).strip().lower() == "related_to":
            return -1
        try:
            tid = self._graph.add_triple(
                subject=str(subject),
                predicate=str(predicate),
                obj=str(obj),
                subject_type=str(nt.get("subject_type", "concept")),
                object_type=str(nt.get("object_type", "concept")),
                knowledge_type=str(nt.get("knowledge_type", "normative")),
                epistemic_status=_clamp_dream_epistemic(nt.get("epistemic_status")),
                confidence=float(nt.get("confidence", 0.8)),
                authority="system",
                system_layer="neocortical",
                reject_normalized_fallback=reject_related_to,
                source_gated=bool(getattr(self, "_run_inputs_gated", False)),
            )
            # E6 gate: REM's justification ids are LLM-echoed — before the
            # gate any digit string landed verbatim, so a hallucinated id
            # became a dangling ref (high-severity orphaned_dependencies
            # health noise). Keep only ids of triples that actually exist,
            # never the new triple itself, deduped.
            valid_ids = {t.get("id") for t in self._graph._triples}  # noqa: SLF001
            justified_ints = validate_justified_by(
                nt.get("justified_by_neocortical_ids") or [],
                valid_ids=valid_ids, self_id=tid,
            )
            for t in self._graph._triples:  # noqa: SLF001
                if t.get("id") == tid:
                    t["justified_by"] = justified_ints
                    if "rationale" in nt:
                        t.setdefault("notes", []).append(str(nt["rationale"]))
                    break
            return tid
        except Exception:
            log.debug("dream-rem: add_triple failed for %s/%s/%s", subject, predicate, obj, exc_info=True)
            return None

    def _reject_hypothesis(
        self, r: dict, *, reject_related_to: bool = False, min_evidence: int = 3,
    ) -> bool:
        """Compatibility wrapper; detailed outcomes drive REM diagnostics."""
        return self._reject_hypothesis_outcome(
            r, reject_related_to=reject_related_to, min_evidence=min_evidence,
        ).applied

    def _reject_hypothesis_outcome(
        self, r: object, *, reject_related_to: bool = False, min_evidence: int = 3,
    ) -> _RejectionOutcome:
        """Move a hypothesis to the counterfactual layer.

        We do NOT delete the original triple. We mutate it in place to
        ``system_layer="counterfactual"`` + ``epistemic_status="rejected_hypothesis"``,
        and we record the defeating evidence in its situational_context.

        ``reject_related_to`` (E1) is forwarded to any replacement triple so it
        inherits the neocortical related_to gate.

        EVIDENCE IS RESOLVED, NEVER TRUSTED (2026-08-23). The skill contract
        always demanded "at least 3 distinct defeating episodes, OR a single
        explicit user statement" — but nothing enforced it, and the old field
        (episode ids) was not even PRESENT in the model's input, so the only
        way to fill it was fabrication. Now: ``defeating_evidence_triple_ids``
        must resolve to real, distinct graph triples (the rejected triple
        itself excluded). One resolved ``authority=explicit`` defeater is
        sufficient on its own (the user said so); otherwise at least
        ``min_evidence`` resolved defeaters are required. A rejection that
        cannot produce that evidence is refused and counted — visibly.
        """
        if not isinstance(r, dict):
            return _RejectionOutcome("invalid_proposal")
        rejected_id = r.get("rejected_triple_id")
        if isinstance(rejected_id, bool) or not isinstance(rejected_id, (int, str)):
            return _RejectionOutcome("invalid_target_id")
        try:
            rejected_id = int(rejected_id)
        except (TypeError, ValueError):
            return _RejectionOutcome("invalid_target_id")

        by_id: dict[int, dict] = {}
        for t in self._graph._triples:  # noqa: SLF001
            tid = t.get("id")
            if isinstance(tid, int):
                by_id[tid] = t

        if rejected_id not in by_id:
            return _RejectionOutcome("target_missing")
        if by_id[rejected_id].get("epistemic_status") == "rejected_hypothesis":
            return _RejectionOutcome("already_rejected")

        defeating_ids: list[int] = []
        evidence = r.get("defeating_evidence_triple_ids") or []
        if not isinstance(evidence, list):
            return _RejectionOutcome("invalid_evidence")
        for x in evidence:
            if isinstance(x, bool) or not isinstance(x, (int, str)):
                continue
            try:
                xi = int(x)
            except (TypeError, ValueError):
                continue
            if xi != rejected_id and xi in by_id and xi not in defeating_ids:
                defeating_ids.append(xi)
        has_explicit_defeater = any(
            by_id[i].get("authority") == "explicit" for i in defeating_ids
        )
        if not has_explicit_defeater and len(defeating_ids) < max(1, min_evidence):
            self._emit_activity(
                "rem_dream_rejection_insufficient_evidence",
                f"REM rejection of triple #{rejected_id} refused: "
                f"{len(defeating_ids)} resolvable defeating triple(s), "
                f"need {min_evidence} (or one explicit-authority defeater)",
                {
                    "triple_id": rejected_id,
                    "resolved_defeaters": defeating_ids,
                    "cited": r.get("defeating_evidence_triple_ids") or [],
                    "reason": r.get("reason"),
                },
                importance="low",
            )
            return _RejectionOutcome("insufficient_evidence")

        for t in self._graph._triples:  # noqa: SLF001
            if t.get("id") != rejected_id:
                continue
            # SAFETY: never reject explicit (user-confirmed) facts.
            if t.get("authority") == "explicit":
                self._emit_activity(
                    "rem_dream_rejection_blocked",
                    f"REM tried to reject user-confirmed triple #{rejected_id}; surfaced as contested instead",
                    {"triple_id": rejected_id, "reason": r.get("reason")},
                    importance="high",
                )
                changed = t.get("epistemic_status") != "contested"
                if changed:
                    t["epistemic_status"] = "contested"
                    self._graph._dirty = True  # noqa: SLF001 — invalidates epistemic read caches too
                return _RejectionOutcome("explicit_authority", contested=changed)
            t["system_layer"] = "counterfactual"
            t["epistemic_status"] = "rejected_hypothesis"
            ctx = t.get("situational_context") or {}
            if not isinstance(ctx, dict):
                ctx = {}
            ctx["rejection_reason"] = r.get("reason")
            # Resolved triple ids — the verifiable trail. The legacy episode
            # key is not written any more; readers accept both (graph.py).
            ctx["defeating_evidence_triples"] = defeating_ids
            t["situational_context"] = ctx
            self._graph._dirty = True  # noqa: SLF001

            # If the LLM provided a replacement triple, write it to neocortical
            replacement = r.get("replacement_triple")
            if isinstance(replacement, dict):
                self._add_rem_neocortical(replacement, reject_related_to=reject_related_to)
            return _RejectionOutcome("applied")
        return _RejectionOutcome("target_missing")

    def _consolidate_episode(self, c: dict, *, older_than_days: int = 14) -> bool:
        """Mark an old hippocampal episode as superseded — its content is now
        in the neocortical layer and the high-resolution detail can decay.

        Age gate (2026-08-23, the previously-unread
        ``consolidate_episodes_older_than_days`` knob): a fresh episode's
        detail is still load-bearing — only episodes whose NEWEST hippocampal
        triple predates the cutoff may be compressed. The model only receives
        old episodes as candidates, but the writer enforces it regardless of
        what the model cites (never trust, always resolve)."""
        ep_id = c.get("episode_id")
        if not ep_id:
            return False
        ep_triples = [
            t for t in self._graph.triples_by_episode(str(ep_id))
            if t.get("system_layer") == "hippocampal"
        ]
        if not ep_triples:
            return False
        cutoff = (
            datetime.now(UTC) - timedelta(days=max(0, older_than_days))
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        newest = max(str(t.get("t_created") or "") for t in ep_triples)
        if newest >= cutoff:
            return False
        marked = 0
        for t in self._graph.triples_by_episode(str(ep_id)):
            if t.get("system_layer") != "hippocampal":
                continue
            if t.get("epistemic_status") == "verified":
                # Verified hippocampal triples (rare — usually from user
                # approval) are not consolidated. Their explicit
                # confirmation makes them load-bearing on their own.
                continue
            t["epistemic_status"] = "superseded"
            self._graph._dirty = True  # noqa: SLF001
            marked += 1
        return marked > 0

    # ── LLM call ───────────────────────────────────────────────────────────

    async def _call_dream_llm(
        self, phase: str, schedule: dict, payload: str
    ) -> Any:
        """Call the LLM for a dream phase. Returns parsed JSON or None.

        The skill body provides the system prompt; the payload is the
        user message containing the input set. Model tier comes from
        the skill schedule. Tokens, temperature, etc. are LLM-provider
        defaults — dreams are not latency-sensitive.
        """
        system_prompt = self._get_skill_body(phase)
        if not system_prompt:
            log.warning("dream-%s: skill body missing, cannot run", phase)
            return None
        # The ontology's vocabulary, which the phases were never shown: they
        # invented predicate names, and most of what the light phase stored
        # fell back to the catch-all.
        vocabulary, predicate_choice = self._vocabulary_for_prompt()
        if vocabulary:
            system_prompt = f"{system_prompt}\n\n{vocabulary}"

        model = self._resolve_model_for_tier(schedule.get("model_tier"), slot=f"dream-{phase}")
        # Lazy import — keeps dream.py importable without the LLM layer
        # during tests that stub the provider.
        from agntspace.llm.base import Message

        call_kwargs: dict = {
            "messages": [Message(role="user", content=payload)],
            "system": system_prompt,
            "model": model,
            "max_tokens": int(schedule.get("max_tokens_per_run", 60000) or 60000),
        }
        # Structured outputs (Fable-era P2, 2026-06-10): pass the phase's
        # parser-contract schema so structured-output-capable cloud models
        # get API-enforced envelopes. The provider gates per model family —
        # local / non-supporting models silently skip enforcement and the
        # writers' defensive guards remain the enforcement layer. Schedule
        # knob ``structured_output`` (default ON) is the per-phase opt-out.
        schema = (
            _PHASE_OUTPUT_SCHEMAS.get(phase)
            if schedule.get("structured_output", True)
            else None
        )
        if schema is not None and predicate_choice:
            schema = _closed_choice_schema(schema, predicate_choice)

        try:
            if schema is not None:
                try:
                    response = await self._llm.complete(
                        **call_kwargs, response_schema=schema,
                    )
                except TypeError:
                    # Established convention: duck-typed stub providers /
                    # older provider builds without the kwarg — retry the
                    # legacy call shape (same TypeError-fallback pattern as
                    # orchestrator prefer_local threading).
                    response = await self._llm.complete(**call_kwargs)
            else:
                response = await self._llm.complete(**call_kwargs)
        except Exception as exc:
            if log_llm_failure(log, "dream-%s: LLM call failed", phase, exc=exc):
                raise TerminalProviderRejection(
                    (getattr(exc, "reason", "") or str(exc)).strip()
                ) from exc
            return None

        # Cost attribution (2026-07-14): dream calls previously bypassed the
        # cost tracker entirely, so dream-phase writes carried NO model in
        # per-file provenance. Record with the resolved model; correlation_id
        # auto-inherits the ambient scope (cron-memory_dream_* / http-*).
        # Guarded for string-stub responses that carry no usage attrs.
        if self._cost_tracker is not None:
            in_tok = getattr(response, "input_tokens", None)
            out_tok = getattr(response, "output_tokens", None)
            if model and in_tok is not None and out_tok is not None:
                try:
                    await self._cost_tracker.record(
                        model=model,
                        input_tokens=int(in_tok or 0),
                        output_tokens=int(out_tok or 0),
                        cache_read_tokens=int(getattr(response, "cache_read_tokens", 0) or 0),
                        cache_write_tokens=int(getattr(response, "cache_write_tokens", 0) or 0),
                        provider_cost=getattr(response, "provider_cost", None),
                        action=f"dream-{phase}",
                        caller="dream",
                    )
                except Exception:
                    log.debug("dream-%s: cost record failed", phase, exc_info=True)

        # complete() returns LLMResponse (dataclass with `.content`); old
        # tests / stubs may still hand back a raw string — support both.
        text = getattr(response, "content", response)
        return extract_json_from_response(text)

    def _vocabulary_for_prompt(self) -> tuple[str, list[str] | None]:
        """The predicate vocabulary as a section for the phase's instructions,
        and the closed list of names for the output schema (None = open).

        Whether it is shown, whether the choice is closed, and the words that
        explain ``proposed_predicate`` are the ontology skill's
        ``config/prompting.yaml`` (Rule 12); the vocabulary itself is rendered
        from the loaded ontology. Any failure here returns "nothing to add":
        the phase then runs as it did before this existed."""
        if self._skill_loader is None:
            return "", None
        try:
            cfg = self._skill_loader.load_skill_config_file("ontology", "prompting.yaml")
        except Exception:
            log.debug("dream: ontology prompting config unreadable", exc_info=True)
            return "", None
        if not isinstance(cfg, dict):
            return "", None
        phases = cfg.get("dream_phases")
        if not isinstance(phases, dict) or not phases.get("include_vocabulary"):
            return "", None
        try:
            from agntspace.memory.ontology import build_extraction_prompt, predicate_names

            vocabulary = build_extraction_prompt()
            names = predicate_names()
        except Exception:
            log.debug("dream: vocabulary unavailable", exc_info=True)
            return "", None
        if not names:
            return "", None
        closed = bool(phases.get("closed_choice"))
        parts = [str(cfg.get("vocabulary_heading") or "").strip(), vocabulary]
        if closed:
            parts.append(str(cfg.get("none_fits_instruction") or "").strip())
        section = "\n\n".join(p for p in parts if p)
        return section, (names if closed else None)

    def _get_skill_body(self, phase: str) -> str:
        """Read the SKILL.md body for the given phase from the loader."""
        if self._skill_loader is None:
            return ""
        skill_name = _SKILL_NAME.get(phase)
        if not skill_name:
            return ""
        try:
            skill = self._skill_loader.get_skill(skill_name)
        except Exception:
            return ""
        if not skill:
            return ""
        return getattr(skill, "body", "") or ""

    def _resolve_model_for_tier(self, tier: str | None, *, slot: str | None = None) -> str | None:
        """Resolve a tier name to a concrete model via the model router.

        ``slot`` (free-model): the dream phase's slot (``dream-light`` /
        ``dream-deep`` / ``dream-rem``). When present AND the router supports
        ``resolve_for``, route through it so a per-phase model assignment is
        honored; otherwise / on any error, fall back to plain ``resolve(tier)``
        (today's behavior). Byte-identical when the assignments flag is off
        (``resolve_for`` with a slot but flag-off == ``resolve(tier)``).
        """
        if not tier or self._model_router is None:
            return None
        if slot and hasattr(self._model_router, "resolve_for"):
            try:
                return self._model_router.resolve_for(tier, slot=slot)
            except Exception:
                pass  # degrade to resolve()
        try:
            return self._model_router.resolve(tier)
        except Exception:
            return None

    # ── Input serialization ───────────────────────────────────────────────

    def _serialize_hippocampal_input(self, triples: list[dict]) -> str:
        """Format hippocampal triples for the deep-dream LLM call.

        Groups by episode_id so the LLM can see the structure of each
        moment as a whole. Includes the situational_context once per
        episode rather than per triple."""
        by_ep: dict[str, list[dict]] = {}
        for t in triples:
            ep = t.get("episode_id") or "unknown"
            by_ep.setdefault(ep, []).append(t)
        episodes = []
        for ep_id, ts in by_ep.items():
            sample = ts[0] if ts else {}
            episodes.append({
                "episode_id": ep_id,
                "situational_context": sample.get("situational_context", {}),
                "affective_weight": sample.get("affective_weight", 0.0),
                "triples": [
                    {
                        "id": t.get("id"),
                        "subject": t.get("subject"),
                        "predicate": t.get("predicate"),
                        "object": t.get("object") or t.get("object_literal"),
                        "knowledge_type": t.get("knowledge_type"),
                        "confidence": t.get("confidence"),
                    }
                    for t in ts
                ],
            })
        return json.dumps({"episodes": episodes}, default=str)

    def _serialize_neocortical_input(
        self,
        triples: list[dict],
        *,
        window_cutoff: str | None = None,
        hippocampal_episodes: list[dict] | None = None,
    ) -> str:
        """Format neocortical triples for the REM-dream LLM call.

        2026-08-23 — the payload now carries everything the output contract
        asks the model to CITE, so every citation is verifiable and none has
        to be invented (the old contract demanded episode ids the payload
        never contained; the counterfactual layer stayed at 0 rows forever):

        - ``role``: ``"evidence"`` (inside the lookback window) vs
          ``"standing_belief"`` (an older belief included for re-examination —
          the "contextual longer-range neocortical state" the skill prompt
          always promised). Only computed when ``window_cutoff`` is given.
        - ``justified_by_episodes``: the durable episode strings deep dream
          stamps on its triples (E6), so provenance survives into REM's view.
        - ``hippocampal_episodes``: the consolidation candidates — episode id
          + triple count — so ``episodes_consolidated`` can cite real ids.
        """
        items = []
        for t in triples:
            item = {
                "id": t.get("id"),
                "subject": t.get("subject"),
                "predicate": t.get("predicate"),
                "object": t.get("object") or t.get("object_literal"),
                "knowledge_type": t.get("knowledge_type"),
                "epistemic_status": t.get("epistemic_status"),
                "authority": t.get("authority"),
                "confidence": t.get("confidence"),
                "justified_by": t.get("justified_by", []),
                "justified_by_episodes": t.get("justified_by_episodes", []),
                "source_date": t.get("source_date"),
            }
            if window_cutoff is not None:
                d = str(t.get("source_date") or "")
                item["role"] = "evidence" if d >= window_cutoff else "standing_belief"
            items.append(item)
        payload: dict = {"neocortical_triples": items}
        if hippocampal_episodes is not None:
            payload["hippocampal_episodes"] = hippocampal_episodes
        return json.dumps(payload, default=str)

    # ── Logging ────────────────────────────────────────────────────────────

    def _emit_activity(
        self,
        action: str,
        summary: str,
        details: dict | None = None,
        importance: str = "medium",
    ) -> None:
        """Emit an ActivityLogger event for a dream cycle. Never raises."""
        if self._activity is None or not hasattr(self._activity, "log"):
            return
        try:
            self._activity.log(
                "memory",
                action,
                summary,
                details or {},
                importance=importance,
            )
        except Exception:
            log.debug("dream: activity.log failed", exc_info=True)

    # ── Prediction history recording ─────────────────────────────────

    async def _run_prediction_maintenance(
        self, result: dict, schedule: dict, hippocampal_triples: list[dict],
    ) -> None:
        """E4: resolve the pending-prediction loop from the deep-dream cycle.

        Two independent steps, both no-ops when no ``PredictionEngine`` is wired
        (it is late-assigned in main.py; None → graceful degradation), each
        isolated so a prediction failure never aborts the deep phase:

          1. ``prune_stale()`` — SYNC, deterministic. Marks pending predictions
             older than ``max_pending_age_days`` as surprising (respecting
             ``min_pending_floor``). This is the backlog drainer that had ZERO
             callers — it drains predictions that have been pending for weeks
             (the audit's 25-pending-since-05-29).
          2. ``validate_predictions(observations)`` — ASYNC, LLM-driven. Feeds
             the still-pending predictions + the last-24h observations to the
             memory-prediction skill so the engine finally SEES the pending set
             (the deep LLM's own path never did — pending predictions are
             neocortical, not in the hippocampal payload it receives).

        Post-state is snapshotted via ``stats()`` so the accuracy history reflects
        the fresh resolutions regardless of each call's return shape.
        """
        # Direct handler wiring (tests) OR the graph back-reference the
        # PredictionEngine sets on the shared graph at construction (runtime).
        engine = getattr(self, "_prediction_engine", None) or getattr(
            self._graph, "_prediction_engine", None,
        )
        if engine is None:
            return
        if schedule.get("prune_stale_predictions", True):
            try:
                pruned = engine.prune_stale()  # SYNC — do NOT await
                if isinstance(pruned, dict):
                    result["predictions_pruned"] = int(pruned.get("stale_pruned", 0))
            except Exception:
                log.debug("dream-deep: prune_stale failed", exc_info=True)
        if schedule.get("validate_predictions", True):
            try:
                observations = self._serialize_hippocampal_input(hippocampal_triples)
                await engine.validate_predictions(observations)
            except Exception:
                log.debug("dream-deep: validate_predictions failed", exc_info=True)
        # Authoritative post-state — independent of each call's return shape.
        try:
            st = engine.stats()
            if isinstance(st, dict):
                result["prediction_stats"] = {
                    k: st.get(k) for k in ("pending", "confirmed", "surprising", "accuracy")
                }
        except Exception:
            log.debug("dream-deep: prediction stats failed", exc_info=True)

    def _append_prediction_history(self) -> None:
        """Append a prediction-stats snapshot to the JSONL history file.

        Called once per deep-dream cycle. Each line is one JSON object:
        ``{timestamp, confirmed, surprising, pending, accuracy}``.
        The file lives at ``memory/predictions-history.jsonl`` in the
        vault and grows at most 365 lines/year (one per daily deep dream).

        Never raises -- history recording is nice-to-have, not load-bearing.
        """
        writer = getattr(self._graph, "_writer", None)
        if writer is None:
            return
        # Walk all triples to compute stats (same logic as PredictionEngine.stats
        # but we don't require the prediction engine to be wired here).
        try:
            confirmed = surprising = pending = 0
            for t in self._graph._triples:  # noqa: SLF001
                outcome = t.get("prediction_outcome")
                if outcome == "pending":
                    pending += 1
                elif outcome == "confirmed":
                    confirmed += 1
                elif outcome == "surprising":
                    surprising += 1
            total = confirmed + surprising
            accuracy = round(confirmed / total, 3) if total > 0 else None
            now_iso = datetime.now(UTC).isoformat()
            entry = json.dumps({
                "timestamp": now_iso,
                "confirmed": confirmed,
                "surprising": surprising,
                "pending": pending,
                "accuracy": accuracy,
            })
            path = "memory/predictions-history.jsonl"
            writer.append(path, entry + "\n", trust_reason="prediction_history")
        except Exception:
            log.debug("dream: _append_prediction_history failed", exc_info=True)

    # ── Dream markdown output files ────────────────────────────────────

    def _write_dream_file(
        self,
        phase: str,
        result: dict,
        *,
        episodes: list[dict] | None = None,
        neocortical_triples: list[dict] | None = None,
        rejected: list[dict] | None = None,
    ) -> None:
        """Write a human-readable markdown summary of a dream cycle.

        Files land at ``memory/dreams/{phase}/YYYY-MM-DD-HHMM.md`` and
        are vault-readable in any text editor or Obsidian. They are
        narrative summaries, not raw JSON -- the structural triples
        live in the graph, these files capture *what the dream did*
        in prose the user can review.

        Never raises -- dream files are nice-to-have, not load-bearing.
        """
        writer = getattr(self._graph, "_writer", None)
        if writer is None:
            return
        try:
            now = datetime.now(UTC)
            filename = now.strftime("%Y-%m-%d-%H%M")
            path = f"memory/dreams/{phase}/{filename}.md"

            lines = [
                "---",
                f'title: "{phase.capitalize()} Dream -- {now.strftime("%Y-%m-%d %H:%M")}"',
                f'date: "{now.strftime("%Y-%m-%d")}"',
                f"phase: {phase}",
                "author: agent",
                "agent: memory-engine",
                f'description: "Memory consolidation -- {phase} dream cycle"',
                "---",
                "",
                f"# {phase.capitalize()} Dream",
                "",
                f"**Phase**: {phase} | **Model tier**: {result.get('model_tier', 'unknown')} | **Duration**: {result.get('duration_ms', 0)}ms",
                "",
            ]

            if phase == PHASE_LIGHT:
                lines.append(f"**Input units**: {result.get('input_units', 0)} | **Triples written**: {result.get('triples_written', 0)}")
                lines.append("")
                if episodes:
                    lines.append("## Episodes Captured")
                    lines.append("")
                    for ep in episodes[:20]:
                        ep_id = ep.get("episode_id", "?")
                        ctx = ep.get("situational_context", {})
                        mood = ctx.get("mood", "neutral")
                        quote = ctx.get("source_quote", "")[:120]
                        n_triples = len(ep.get("triples", []))
                        lines.append(f"- **{ep_id}** (mood: {mood}, {n_triples} triples)")
                        if quote:
                            lines.append(f'  > "{quote}"')
                    lines.append("")

            elif phase == PHASE_DEEP:
                lines.append(f"**Neocortical patterns**: {result.get('triples_written', 0)} | **Predictions validated**: {result.get('predictions_validated', 0)} | **Contradictions surfaced**: {result.get('contradictions_surfaced', 0)}")
                lines.append("")
                if neocortical_triples:
                    lines.append("## Patterns Extracted")
                    lines.append("")
                    for nt in neocortical_triples[:30]:
                        subj = nt.get("subject", "?")
                        pred = nt.get("predicate", "?").replace("_", " ")
                        obj = nt.get("object", "?")
                        rationale = nt.get("rationale", "")
                        lines.append(f"- **{subj}** {pred} **{obj}**")
                        if rationale:
                            lines.append(f"  *{rationale}*")
                    lines.append("")

            elif phase == PHASE_REM:
                lines.append(f"**Normative patterns**: {result.get('triples_written', 0)} | **Hypotheses rejected**: {result.get('rejected_hypotheses', 0)} | **Episodes consolidated**: {result.get('episodes_consolidated', 0)}")
                lines.append("")
                diagnostics = result.get("rem_diagnostics") or {}
                lines.append(f"**Outcome**: {diagnostics.get('outcome', 'unknown')}")
                proposed = diagnostics.get("proposed_rejections")
                lines.append(f"**Rejections proposed**: {proposed if proposed is not None else 'unknown'} | **Refused**: {json.dumps(diagnostics.get('refused_rejections', {}), sort_keys=True)}")
                lines.append("")
                if rejected:
                    lines.append("## Hypotheses Rejected")
                    lines.append("")
                    for r in rejected[:10]:
                        reason = r.get("reason", "no reason given")
                        lines.append(f"- {reason}")
                    lines.append("")

            if result.get("error"):
                lines.append("## Error")
                lines.append("")
                lines.append(f"```\n{result['error']}\n```")
                lines.append("")

            content = "\n".join(lines)
            writer.write(path, content, trust_reason="dream_output")
        except Exception:
            log.debug("dream: _write_dream_file failed for %s", phase, exc_info=True)


# ── Input gathering helpers (Phase 6C) ──────────────────────────────────────
#
# These functions are pure data-access helpers — they read recent chat
# turns / hippocampal triples / neocortical triples from their respective
# stores and shape them as input dicts for the corresponding dream phase.
# They contain NO strategy: no thresholds, no filters beyond the time
# window, no priority logic. The dream phases themselves (driven by their
# skills) decide what to do with the input set.
#
# Tests call them directly with stub stores; the cron registration helper
# below wires them with the real ConversationMemory and KnowledgeGraph.


async def gather_recent_chat_turns(
    conversation_memory: object,
    *,
    lookback_hours: int = 12,
    max_turns: int = 50,
    now: datetime | None = None,
    input_filter: dict | None = None,
    stats_out: dict | None = None,
) -> list[dict]:
    """Pair user→assistant messages from the last N hours into chat turns.

    A "turn" is a user message followed by the next assistant response in
    the same conversation. Whether tool/system messages between them are
    folded into the turn's content is policy (``input_filter.folded_roles``
    — the shipped YAML folds NONE: tool output and system chatter are
    machine-generated, not the user's real-world signal). Each turn becomes
    one light dream input unit with shape:

        {
            "source_unit": "chat_turn",
            "source_ref": "<conversation_id>:<user_message_id>",
            "content": "user: ...\\nassistant: ...",
            "when": <iso8601 of the user message>,
        }

    The ``source_ref`` includes the user message id so the deterministic
    ``make_episode_id`` produces stable ids — re-running the light phase
    on the same window is idempotent.

    ``conversation_memory`` must expose ``get_messages_since(since_iso, limit)``
    returning a list of dicts with ``conversation_id``, ``message_id``,
    ``role``, ``content``, ``created_at``. We pass it as ``object`` rather
    than the real type to keep test stubs simple.
    """
    when = now or datetime.now(UTC)
    cutoff = (when - timedelta(hours=lookback_hours)).isoformat()
    try:
        rows = await conversation_memory.get_messages_since(cutoff, limit=max_turns * 4)
        if stats_out is not None:
            # Capture-funnel observability (2026-08-21): the raw message
            # count is the funnel's mouth — without it, "0 units" cannot be
            # told apart from "0 messages" (dead pipe vs quiet hours).
            stats_out["messages_seen"] = len(rows)
    except Exception:
        # The dead-pipe case: swallowing this WITHOUT a trace is what made
        # "0 units" indistinguishable from quiet hours (2026-08-21 yield
        # investigation). The run still degrades gracefully — but the
        # funnel says the mouth FAILED, not that it was empty.
        if stats_out is not None:
            stats_out["gather_error"] = True
        log.debug("dream: get_messages_since failed", exc_info=True)
        return []

    # E5 input filter (fail-open, the E2/REM pattern): junk or absent config
    # keeps legacy behavior — fold every intermediate role, no ack skipping.
    # The shipped light schedule.yaml carries the policy (test-pinned).
    folded_roles: set[str] | None = None  # None = fold everything (legacy)
    min_user_chars = 0
    if isinstance(input_filter, dict) and input_filter.get("enabled", True):
        fr = input_filter.get("folded_roles")
        if isinstance(fr, list):
            folded_roles = {str(r).strip().lower() for r in fr if str(r).strip()}
        try:
            min_user_chars = max(0, int(input_filter.get("min_user_chars", 0)))
        except (TypeError, ValueError):
            min_user_chars = 0

    # Group by conversation, walk in order, pair user→assistant
    by_conv: dict[str, list[dict]] = {}
    for row in rows:
        by_conv.setdefault(row["conversation_id"], []).append(row)

    skipped_acks = 0
    turns: list[dict] = []
    for conv_id, msgs in by_conv.items():
        i = 0
        while i < len(msgs):
            msg = msgs[i]
            if msg.get("role") == "user":
                # Find the next assistant response
                user_content = str(msg.get("content", "") or "")
                content_parts = [f"user: {user_content}"]
                user_msg_id = msg.get("message_id", "")
                user_when = msg.get("created_at", "")
                j = i + 1
                while j < len(msgs):
                    nxt = msgs[j]
                    nxt_role = nxt.get("role")
                    if nxt_role == "user":
                        # New turn starts before this one's assistant arrived
                        break
                    if nxt_role == "assistant":
                        content_parts.append(f"assistant: {nxt.get('content', '')}")
                        j += 1
                        break
                    # Tool/system message between user and assistant — folded
                    # only when policy allows it (E5: machine chatter is not
                    # the user's real-world signal).
                    if folded_roles is None or str(nxt_role).lower() in folded_roles:
                        content_parts.append(f"{nxt_role}: {nxt.get('content', '')}")
                    j += 1
                # E5: a pure-ack turn ("ok"/"ja"/"👍") carries no user-world
                # signal — everything informative in it is agent-authored
                # (finance-draft confirmations are the canonical class), and
                # agent prose is never a light-dream source (the RC3 line).
                if min_user_chars and len(user_content.strip()) < min_user_chars:
                    skipped_acks += 1
                    i = j
                    continue
                turns.append({
                    "source_unit": "chat_turn",
                    "source_ref": f"{conv_id}:{user_msg_id}",
                    "content": "\n".join(content_parts),
                    "when": user_when,
                })
                i = j
            else:
                i += 1
    if skipped_acks:
        log.debug("dream: light input filter skipped %d ack-only turns", skipped_acks)

    # Hard cap. Light dream's own schedule.yaml further caps via max_episodes_per_run.
    if max_turns > 0 and len(turns) > max_turns:
        turns = turns[-max_turns:]
    if stats_out is not None:
        stats_out["turns_paired"] = len(turns)
    return turns


def gather_hippocampal_window(
    graph: KnowledgeGraph,
    *,
    lookback_hours: int = 24,
    now: datetime | None = None,
) -> list[dict]:
    """Return hippocampal triples whose ``last_accessed`` is within the window.

    For freshly-added hippocampal triples ``last_accessed`` equals the
    creation time (``add_triple`` sets it to ``now`` at construction).
    Querying a triple later bumps ``last_accessed``, but in practice the
    deep dream's 24h window is generous enough that this is acceptable —
    a re-queried hippocampal triple is still recent and worth re-processing.

    The deep phase's strict input contract is "the agent's recent
    experience"; what matters is freshness, not creation timestamps.
    """
    when = now or datetime.now(UTC)
    cutoff_iso = (when - timedelta(hours=lookback_hours)).isoformat()
    out = []
    for t in graph.triples_by_layer("hippocampal"):
        last = t.get("last_accessed") or t.get("source_date") or ""
        if last >= cutoff_iso:
            out.append(t)
    return out


_JOURNAL_SECTION_RE = re.compile(r"^## ([^\n]+)$", re.MULTILINE)
_TIMESTAMP_LINE_RE = re.compile(r"^\s*-\s*(\d{2}):(\d{2})\s*—", re.MULTILINE)


def _split_journal_sections(body: str) -> list[tuple[str, str]]:
    """Split a journal file body into ``[(section_heading, section_content), ...]``.

    Sections are delimited by ``## Heading`` lines. Text before the first
    ``##`` is dropped (typically empty or frontmatter artifacts). Empty
    sections (no content beyond whitespace, HTML comments, or italic hints)
    are filtered out — they're placeholder scaffolding the user hasn't
    filled in and contain no semantic signal.
    """
    matches = list(_JOURNAL_SECTION_RE.finditer(body))
    if not matches:
        return []
    out: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        heading = m.group(1).strip()
        content_start = m.end()
        content_end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        content = body[content_start:content_end]
        # Strip HTML comments and italic-only hint lines (template scaffolding)
        stripped = re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)
        stripped = re.sub(r"^\*[^*\n]+\*\s*$", "", stripped, flags=re.MULTILINE).strip()
        if stripped:
            out.append((heading, stripped))
    return out


async def gather_recent_journal_entries(
    vault_reader: object,
    *,
    lookback_hours: int = 12,
    max_entries: int = 30,
    now: datetime | None = None,
) -> list[dict]:
    """Emit one light-dream unit per non-empty user-journal section modified in window.

    Scans ``journal/user/*.md``. Each file is split into ``## Sections``;
    each non-empty section becomes one input unit::

        {
            "source_unit": "journal_entry",
            "source_ref": "journal/user/2026-04-18.md#thoughts",
            "content": "<section heading + body>",
            "when": <iso of first HH:MM in section, else file mtime>,
        }

    Section-level granularity means ``make_episode_id(source_ref, when)``
    is stable across runs — re-processing the same file doesn't create
    new episodes for untouched sections. A later edit to "Thoughts" only
    triggers re-extraction for that section, not the whole file.

    Only reads files whose mtime is within ``lookback_hours``. User-
    authored prose is the target; the agent-journal (``journal/agnt/``)
    is already LLM-structured output and isn't included here.

    Returns ``[]`` silently when the reader or journal directory is
    missing — the engine must degrade gracefully per Rule 12.
    """
    if vault_reader is None:
        return []
    when = now or datetime.now(UTC)
    cutoff_ts = (when - timedelta(hours=lookback_hours)).timestamp()

    try:
        files = vault_reader.list_files(directory="journal/user", pattern="*.md")
    except Exception:
        log.debug("dream: list_files(journal/user) failed", exc_info=True)
        return []

    units: list[dict] = []
    for path in files:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff_ts:
            continue

        try:
            doc = vault_reader.read(f"journal/user/{path.name}")
        except Exception:
            log.debug("dream: journal read failed for %s", path.name, exc_info=True)
            continue

        for heading, section_body in _split_journal_sections(doc.content):
            section_slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-") or "section"
            source_ref = f"journal/user/{path.name}#{section_slug}"
            # Extract first HH:MM timestamp in the section as "when", else file mtime
            ts_match = _TIMESTAMP_LINE_RE.search(section_body)
            if ts_match:
                date_part = path.stem.replace("user-journal_", "")
                try:
                    # Both halves are LOCAL: date_part comes from the journal
                    # filename (named by local_today()) and HH:MM is written by
                    # journal/service.py using now_local(). Stapling "+00:00"
                    # onto them RELABELLED that local wall clock as UTC and
                    # moved the instant by the user's whole offset — then baked
                    # it into episode_id via make_episode_id, so it persisted on
                    # every hippocampal triple and broke the "ISO orders
                    # episodes chronologically" contract against the two
                    # fromtimestamp fallbacks beside it (which are correct).
                    # Attach the real zone, then normalise to UTC so all three
                    # branches emit the same comparable form.
                    from agntspace.infra.timezone import get_tz

                    section_when = (
                        datetime.fromisoformat(
                            f"{date_part}T{ts_match.group(1)}:{ts_match.group(2)}:00"
                        )
                        .replace(tzinfo=get_tz())
                        .astimezone(UTC)
                        .isoformat()
                    )
                except ValueError:
                    section_when = datetime.fromtimestamp(mtime, UTC).isoformat()
            else:
                section_when = datetime.fromtimestamp(mtime, UTC).isoformat()

            units.append({
                "source_unit": "journal_entry",
                "source_ref": source_ref,
                "content": f"## {heading}\n\n{section_body}",
                "when": section_when,
            })

    if max_entries > 0 and len(units) > max_entries:
        # Newest sections win when over budget
        units.sort(key=lambda u: u.get("when", ""), reverse=True)
        units = units[:max_entries]
    return units


# Agent-authored progress sections in a goal/task file — skipped so the unit
# carries the user's real-world INTENT, not the agent's operational narration
# (the RC3 line: never feed agent-generated operational prose to extraction).
_AGENT_PROGRESS_SECTIONS = frozenset({"log", "history", "progress", "activity", "updates"})  # arch:deterministic — canonical agent-progress section headings


async def gather_recent_goals(
    vault_reader: object,
    *,
    lookback_hours: int = 12,
    max_entries: int = 30,
    now: datetime | None = None,
) -> list[dict]:
    """Emit one light-dream unit per user goal modified in the window.

    Scans ``goals/*.md`` — the user's first-class, cross-project goals ("learn
    German at B2", "roll out ModelGraphX to business clients", the
    market-penetration deadline). A goal is user-authored, real-world intent:
    exactly the kind of fact the retired daily-memory extraction used to
    capture and, for several, the ONLY source (2026-07-07 Phase-1b
    knowledge-capture finding — ~36 real facts were uniquely daily-memory
    sourced). Capturing them HERE, episodically + grounded in the real goal
    file, is the RC3-correct path: deep dream then consolidates to neocortical
    WITH justification chains — never by mining the agent's own synthesis.

    Agent-written progress sections (``## Log``/``## History``/…) are SKIPPED
    (``_AGENT_PROGRESS_SECTIONS``) so the unit carries intent, not operational
    narration. Emits ``{source_unit:"goal", source_ref, content, when}``.
    Degrades to ``[]`` when the reader or goals dir is missing.
    """
    if vault_reader is None:
        return []
    when = now or datetime.now(UTC)
    cutoff_ts = (when - timedelta(hours=lookback_hours)).timestamp()
    try:
        files = vault_reader.list_files(directory="goals", pattern="*.md")
    except Exception:
        log.debug("dream: list_files(goals) failed", exc_info=True)
        return []

    units: list[dict] = []
    for path in files:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            continue
        if mtime < cutoff_ts:
            continue
        try:
            doc = vault_reader.read(f"goals/{path.name}")
        except Exception:
            log.debug("dream: goal read failed for %s", path.name, exc_info=True)
            continue
        kept = [
            f"## {heading}\n\n{body}"
            for heading, body in _split_journal_sections(doc.content)
            if heading.strip().lower() not in _AGENT_PROGRESS_SECTIONS and body.strip()
        ]
        content = "\n\n".join(kept) if kept else (doc.content or "").strip()
        if not content:
            continue
        title = path.stem.replace("-", " ")
        units.append({
            "source_unit": "goal",
            "source_ref": f"goals/{path.name}",
            "content": f"# Goal: {title}\n\n{content}",
            "when": datetime.fromtimestamp(mtime, UTC).isoformat(),
        })

    if max_entries > 0 and len(units) > max_entries:
        units.sort(key=lambda u: u.get("when", ""), reverse=True)
        units = units[:max_entries]
    return units


def gather_neocortical_window(
    graph: KnowledgeGraph,
    *,
    lookback_days: int = 7,
    now: datetime | None = None,
    input_filter: dict | None = None,
    standing_beliefs: dict | None = None,
) -> list[dict]:
    """Return neocortical triples whose ``source_date`` is within the window.

    REM dream operates at daily granularity (its window is 7 days by
    default), so source_date (YYYY-MM-DD) is sufficient. Includes user-
    confirmed (explicit authority) triples in the input but the REM
    skill is responsible for never rejecting them — the safety rail
    lives in the handler (see ``DreamPhaseHandler._reject_hypothesis``).

    ``input_filter`` (E2, from the rem schedule.yaml ``input_filter:``
    block): drops triples whose SUBJECT is system exhaust — a blocklisted
    registry ``entity_type`` (``document`` news pages, ``ai_agent``
    specialists) or an exact blocklisted slug — so REM reasons over the
    USER's life, not the pipeline's. ``authority=explicit`` triples are
    NEVER filtered. ``None`` / ``enabled: false`` / junk config → no
    filtering (fail-open).

    ``standing_beliefs`` (2026-08-23, rem schedule.yaml ``standing_beliefs:``
    block): ALSO include the agent's standing conclusions — active,
    non-verified neocortical triples of the configured ``knowledge_types``
    (default normative + intentional), REGARDLESS of age, capped newest-
    first. This is the "contextual longer-range neocortical state" the REM
    skill prompt promised from day one and never received: without it the
    hypotheses worth rejecting (deep/REM conclusions from earlier weeks)
    were invisible, their ids uncitable, and the counterfactual layer
    stayed empty for the system's whole life. The same subject filter
    applies to them; the rejection safety rail (never explicit) stays in
    the handler.
    """
    when = now or datetime.now(UTC)
    cutoff_date = (when - timedelta(days=lookback_days)).strftime("%Y-%m-%d")
    out = []
    for t in graph.triples_by_layer("neocortical"):
        d = t.get("source_date") or ""
        if d >= cutoff_date:
            out.append(t)

    flt = input_filter if isinstance(input_filter, dict) else None
    type_block: set[str] = set()
    slug_block: set[str] = set()
    if flt and flt.get("enabled", True):
        try:
            type_block = {str(x).strip().lower() for x in (flt.get("subject_type_blocklist") or [])}
            slug_block = {str(x).strip().lower() for x in (flt.get("subject_blocklist") or [])}
        except Exception:
            type_block, slug_block = set(), set()

    entities = getattr(getattr(graph, "_registry", None), "entities", None) or {}

    def _allowed(t: dict) -> bool:
        if not type_block and not slug_block:
            return True  # no filter configured — fail open
        if t.get("authority") == "explicit":
            return True  # user-confirmed beliefs stay in REM's view, always
        subj = str(t.get("subject") or "").strip().lower()
        if subj in slug_block:
            return False
        ent = entities.get(subj)
        etype = str((ent or {}).get("entity_type") or "").strip().lower()
        return etype not in type_block

    kept = [t for t in out if _allowed(t)]
    dropped = len(out) - len(kept)
    if dropped:
        log.info(
            "rem input filter: dropped %d of %d neocortical triples "
            "(system-exhaust subjects: document/ai_agent/blocklist)",
            dropped, len(out),
        )

    # ── Standing beliefs (2026-08-23) ──
    # Default ON when the schedule carries no block: a pre-upgrade vault's
    # user-preserved rem schedule.yaml must still gain the fix, or the
    # counterfactual layer stays structurally empty exactly where it has
    # been empty the longest. `standing_beliefs: {enabled: false}` opts out.
    sb = standing_beliefs if isinstance(standing_beliefs, dict) else {}
    if not sb.get("enabled", True):
        return kept
    try:
        cap = int(sb.get("cap", 40) or 40)
    except (TypeError, ValueError):
        cap = 40
    kts = {
        str(x).strip().lower()
        for x in (sb.get("knowledge_types") or ["normative", "intentional"])
        if str(x).strip()
    }
    seen_ids = {t.get("id") for t in kept}
    candidates = [
        t
        for t in graph.triples_by_layer("neocortical")
        if t.get("id") not in seen_ids
        and t.get("status", "active") == "active"
        and str(t.get("knowledge_type") or "").strip().lower() in kts
        and t.get("epistemic_status") not in ("verified", "retracted", "superseded", "rejected_hypothesis")
        and _allowed(t)
    ]
    candidates.sort(
        key=lambda t: str(t.get("last_encountered") or t.get("t_created") or ""),
        reverse=True,
    )
    added = candidates[: max(0, cap)]
    if added:
        log.info(
            "rem standing beliefs: %d standing conclusion(s) joined the %d-triple "
            "evidence window (knowledge_types=%s, cap=%d)",
            len(added), len(kept), sorted(kts), cap,
        )
    return kept + added


def gather_hippocampal_episodes(
    graph: KnowledgeGraph,
    *,
    older_than_days: int = 14,
    cap: int = 30,
    now: datetime | None = None,
) -> list[dict]:
    """Consolidation candidates for REM's ``episodes_consolidated`` output.

    2026-08-23 — the output contract asks the model to cite an ``episode_id``,
    but the REM payload never contained one, so the feature was structurally
    unfeedable (0 consolidations in the system's whole life). This returns
    the citable set: distinct hippocampal episodes whose NEWEST non-superseded
    triple predates the age cutoff (fresh detail is still load-bearing),
    oldest first, capped. The writer re-verifies the age regardless of what
    the model cites (``_consolidate_episode`` — never trust, always resolve).
    """
    when = now or datetime.now(UTC)
    cutoff = (when - timedelta(days=max(0, older_than_days))).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    groups: dict[str, dict] = {}
    for t in graph.triples_by_layer("hippocampal"):
        ep = str(t.get("episode_id") or "")
        if not ep or t.get("epistemic_status") == "superseded":
            continue
        g = groups.setdefault(ep, {"episode_id": ep, "triple_count": 0, "newest": ""})
        g["triple_count"] += 1
        created = str(t.get("t_created") or "")
        if created > g["newest"]:
            g["newest"] = created
    out = [g for g in groups.values() if g["newest"] and g["newest"] < cutoff]
    out.sort(key=lambda g: g["newest"])
    return out[: max(0, cap)]


# ── Cron registration ──────────────────────────────────────────────────────


def _resolve_user_name(vault_reader: object | None) -> str | None:
    """Read the user's canonical name from USER.md for first-person resolution.

    Light-dream payloads are raw prose with no identity context — the LLM
    has no way to know who "I" / "me" / "my" refer to. Tagging every unit
    with ``user_name`` lets the skill prompt instruct the model to
    substitute the canonical name, so `(Brigita, child_of, "me")` becomes
    `(Brigita, child_of, "Romanas Wolfsborg")` — which the entity
    registry can resolve as a real node instead of an unlinked placeholder.

    Returns ``None`` when USER.md is missing, unreadable, or the Name
    field hasn't been filled in (still `[Your name]` placeholder). In
    that case the skill prompt should fall back to leaving pronouns
    unresolved rather than fabricating.
    """
    if vault_reader is None:
        return None
    try:
        doc = vault_reader.read("system/identity/USER.md")
        text = getattr(doc, "content", None) or getattr(doc, "raw", "") or str(doc)
    except Exception:
        return None
    if not text:
        return None
    m = re.search(r"\*\*Name\*\*:\s*(.+)", text)
    if not m:
        return None
    name = m.group(1).strip()
    # Skip unfilled placeholder markers like "[Your name]".
    if not name or name.startswith("["):
        return None
    return name


async def run_light_over_recent(
    handler: DreamPhaseHandler,
    conversation_memory: object | None,
    vault_reader: object | None,
    skill_loader: SkillLoader,
) -> dict:
    """Pull fresh units from all enabled sources and run one light-dream pass.

    Used by both the cron tick (safety net) and the journal-edit push
    trigger. Sources are toggleable via ``schedule.yaml``::

        sources:
          chat_turns: true        # default
          journal_entries: true   # default
          goals: true             # default (2026-07-07) — user's first-class goals

    Sources are the user's REAL-WORLD inputs (chat, journal, goals); agent-
    authored operational prose (observations, daily-memory, briefings) is never
    a source — that is the RC3 line. A disabled source contributes no units. If all are disabled or
    yield nothing, ``run_light`` still runs and records an empty pass
    (``skipped_reason: no_input``) so the cron tick leaves a trace.
    """
    schedule = load_phase_schedule(skill_loader, PHASE_LIGHT)
    lookback = int(schedule.get("lookback_hours", 12) or 12)
    max_units = int(schedule.get("max_episodes_per_run", 30) or 30)
    sources = schedule.get("sources") or {}
    # Defaults-on: if the YAML doesn't list a source at all, include it.
    use_chat = bool(sources.get("chat_turns", True))
    use_journal = bool(sources.get("journal_entries", True))
    use_goals = bool(sources.get("goals", True))

    units: list[dict] = []
    funnel: dict = {"lookback_hours": lookback}
    if use_chat and conversation_memory is not None:
        try:
            chat_stats: dict = {}
            units += await gather_recent_chat_turns(
                conversation_memory,
                lookback_hours=lookback,
                max_turns=max_units,
                input_filter=schedule.get("input_filter"),
                stats_out=chat_stats,
            )
            funnel.update(chat_stats)
            funnel["chat_units"] = funnel.get("turns_paired", 0)
            if chat_stats.get("gather_error"):
                funnel["chat_gather_error"] = True
        except Exception:
            funnel["chat_gather_error"] = True
            log.debug("dream: gather_recent_chat_turns failed", exc_info=True)
    if use_journal and vault_reader is not None:
        try:
            before = len(units)
            units += await gather_recent_journal_entries(
                vault_reader,
                lookback_hours=lookback,
                max_entries=max_units,
            )
            funnel["journal_units"] = len(units) - before
        except Exception:
            funnel["journal_gather_error"] = True
            log.debug("dream: gather_recent_journal_entries failed", exc_info=True)
    if use_goals and vault_reader is not None:
        try:
            before = len(units)
            units += await gather_recent_goals(
                vault_reader,
                lookback_hours=lookback,
                max_entries=max_units,
            )
            funnel["goal_units"] = len(units) - before
        except Exception:
            funnel["goal_gather_error"] = True
            log.debug("dream: gather_recent_goals failed", exc_info=True)

    # Tag every unit with the canonical user name so the skill prompt
    # can resolve first-person pronouns to a real entity. Journal units
    # especially are almost always written in first person.
    user_name = _resolve_user_name(vault_reader)
    if user_name:
        for u in units:
            u.setdefault("user_name", user_name)

    result = await handler.run_light(units)
    # The funnel is observability, never behavior: attach after the run so
    # a reader of any light result can see where inputs came from — and
    # where they vanished (Rule 20 for memory: a zero must be explainable).
    result["funnel"] = funnel
    return result


async def register_dream_cron(
    cron: object,
    handler: DreamPhaseHandler,
    conversation_memory: object,
    graph: KnowledgeGraph,
    skill_loader: SkillLoader,
    vault_reader: object | None = None,
) -> dict[str, dict]:
    """Wire the three dream phases into the persistent cron scheduler.

    Reads the cron expression from each phase's ``schedule.yaml`` (so
    cadence stays user-editable per Rule 12) and registers the matching
    handler with the scheduler. Each handler closes over the gathering
    helpers and the dream handler instance.

    ``vault_reader`` is optional — when provided, the light dream also
    pulls user-journal sections as hippocampal episodes. When absent
    (or disabled via skill config), only chat turns are captured.

    Returns a dict mapping phase name → ``{schedule, registered}`` so
    callers can log what was registered. Never raises — a missing skill
    config falls back to the documented default cron expression and
    logs a warning.
    """
    if cron is None or not hasattr(cron, "register_handler") or not hasattr(cron, "add_job"):
        log.warning("dream: cron scheduler missing or incompatible; dreams will not be scheduled")
        return {}

    # ── Light dream action ──
    async def _action_light() -> str:
        result = await run_light_over_recent(
            handler, conversation_memory, vault_reader, skill_loader,
        )
        if not result.get("success", True):
            raise RuntimeError(f"light dream failed: {result.get('error', 'unknown')}")
        f = result.get("funnel") or {}
        _new = result.get("new_rows")
        return (
            f"light dream: {result.get('triples_written', 0)} hippocampal triples captured"
            + (f" ({_new} new rows)" if isinstance(_new, int) else "")
            + " | "
            f"funnel: {f.get('messages_seen', 0)} msgs -> {f.get('turns_paired', 0)} turns"
            f" (+{f.get('journal_units', 0)} journal, +{f.get('goal_units', 0)} goals)"
            f" -> {result.get('input_units', 0)} units -> {result.get('eligible_units', 0)} eligible"
            f" ({result.get('already_processed', 0)} already processed"
            f", {result.get('gated_excluded', 0)} gated)"
            + (f" | skipped: {result['skipped_reason']}" if result.get("skipped_reason") else "")
        )

    # ── Deep dream action ──
    async def _action_deep() -> str:
        schedule = load_phase_schedule(skill_loader, PHASE_DEEP)
        lookback = int(schedule.get("lookback_hours", 24) or 24)
        triples = gather_hippocampal_window(graph, lookback_hours=lookback)
        result = await handler.run_deep(triples)
        if not result.get("success", True):
            raise RuntimeError(f"deep dream failed: {result.get('error', 'unknown')}")
        return (
            f"deep dream: {result.get('triples_written', 0)} neocortical patterns, "
            f"{result.get('contradictions_surfaced', 0)} contradictions surfaced"
        )

    # ── REM dream action ──
    async def _action_rem() -> str:
        schedule = load_phase_schedule(skill_loader, PHASE_REM)
        lookback = int(schedule.get("lookback_days", 7) or 7)
        triples = gather_neocortical_window(
            graph, lookback_days=lookback,
            input_filter=schedule.get("input_filter"),  # E2 — user-anchored subjects
            standing_beliefs=schedule.get("standing_beliefs"),  # 2026-08-23 — the rejectable set
        )
        result = await handler.run_rem(triples)
        if not result.get("success", True):
            raise RuntimeError(f"rem dream failed: {result.get('error', 'unknown')}")
        return (
            f"rem dream: {result.get('triples_written', 0)} normative patterns, "
            f"{result.get('rejected_hypotheses', 0)} hypotheses rejected, "
            f"{result.get('episodes_consolidated', 0)} episodes consolidated; "
            f"outcome={(result.get('rem_diagnostics') or {}).get('outcome', 'unknown')}; "
            f"skipped={result.get('skipped_reason') or 'none'}; "
            f"rejection diagnostics={json.dumps(result.get('rem_diagnostics') or {}, sort_keys=True)}"
        )

    # Register the three actions with the cron scheduler
    try:
        cron.register_handler("memory_dream_light", _action_light)
        cron.register_handler("memory_dream_deep", _action_deep)
        cron.register_handler("memory_dream_rem", _action_rem)
    except Exception:
        log.exception("dream: failed to register cron handlers")
        return {}

    # Add the three cron jobs, reading their schedules from the skills.
    # Defaults match the documented OpenClaw cadence (light 6h, deep 3am
    # daily, REM 5am sunday) when the YAML is missing.
    DEFAULT_CRONS = {
        PHASE_LIGHT: "0 */6 * * *",
        PHASE_DEEP: "0 3 * * *",
        PHASE_REM: "0 5 * * 0",
    }
    registered: dict[str, dict] = {}
    for phase in (PHASE_LIGHT, PHASE_DEEP, PHASE_REM):
        schedule = load_phase_schedule(skill_loader, phase)
        cron_expr = schedule.get("cron") if isinstance(schedule.get("cron"), str) else None
        if not cron_expr:
            cron_expr = DEFAULT_CRONS[phase]
            log.warning(
                "dream: %s phase has no cron in schedule.yaml; using default %s",
                phase, cron_expr,
            )
        try:
            await cron.add_job(
                name=f"memory_dream_{phase}",
                schedule=cron_expr,
                action=f"memory_dream_{phase}",
                deliver_to="observations",
            )
            registered[phase] = {"schedule": cron_expr, "registered": True}
        except Exception:
            log.exception("dream: failed to add cron job for %s", phase)
            registered[phase] = {"schedule": cron_expr, "registered": False}

    log.info("dream: registered %d cron jobs: %s", len(registered), list(registered.keys()))
    return registered
