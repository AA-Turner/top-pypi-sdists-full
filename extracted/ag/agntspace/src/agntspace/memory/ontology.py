"""Ontology — formal schema for the knowledge graph.

Architecture:
- Engine (this file): validation, inference, loading. Stable code.
- Vocabulary (ontology.yaml): entity types, predicates, inference rules. Agent-extensible.
- Skills (SKILL.md): strategy for when/how to propose changes.

Code provides the engine. YAML provides the vocabulary. Skills provide the strategy.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

log = logging.getLogger(__name__)

# Authority weights for scoring — explicit facts outrank inferred ones
AUTHORITY_WEIGHTS: dict[str, float] = {"explicit": 3.0, "system": 2.0, "inferred": 1.0}


# ── Entity Type Hierarchy ──
# These stay as a Python enum because they're used in type signatures.
# The YAML can add aliases but the core types are stable.


class EntityType(str, Enum):
    """What kind of thing an entity is."""

    THING = "thing"

    # Agents — things that act
    PERSON = "person"
    ORGANIZATION = "organization"
    AI_AGENT = "ai_agent"

    # Abstracts — ideas, happenings, choices
    CONCEPT = "concept"
    SKILL = "skill"
    EVENT = "event"
    DECISION = "decision"

    # Artifacts — created things
    PROJECT = "project"
    TASK = "task"
    GOAL = "goal"
    DOCUMENT = "document"
    SOURCE_SUMMARY = "source_summary"
    PRODUCT = "product"
    BOOK = "book"

    # Possessions — owned things + their classification (ENTI asset import)
    BELONGING = "belonging"
    ITEM_ABSTRACT = "item_abstract"
    CATEGORY = "category"

    # Places
    PLACE = "place"


# Groups — used by YAML domain/range references
ENTITY_GROUPS: dict[str, set[EntityType]] = {
    "agent": {EntityType.PERSON, EntityType.ORGANIZATION, EntityType.AI_AGENT},
    "abstract": {EntityType.CONCEPT, EntityType.SKILL, EntityType.EVENT, EntityType.DECISION,
                 EntityType.ITEM_ABSTRACT, EntityType.CATEGORY},
    "artifact": {EntityType.PROJECT, EntityType.TASK, EntityType.GOAL, EntityType.DOCUMENT, EntityType.SOURCE_SUMMARY,
                 EntityType.PRODUCT, EntityType.BOOK},
    "possession": {EntityType.BELONGING},
    "place": {EntityType.PLACE},
    "any": set(EntityType),
}

# Convenience aliases
AGENT_TYPES = ENTITY_GROUPS["agent"]
ABSTRACT_TYPES = ENTITY_GROUPS["abstract"]
ARTIFACT_TYPES = ENTITY_GROUPS["artifact"]
ALL_TYPES = ENTITY_GROUPS["any"]

# Legacy type mapping (string -> EntityType)
LEGACY_TYPE_MAP: dict[str, EntityType] = {
    "person": EntityType.PERSON,
    "company": EntityType.ORGANIZATION,
    "organization": EntityType.ORGANIZATION,
    "org": EntityType.ORGANIZATION,
    "institution": EntityType.ORGANIZATION,
    "project": EntityType.PROJECT,
    "concept": EntityType.CONCEPT,
    "topic": EntityType.CONCEPT,
    "idea": EntityType.CONCEPT,
    "theme": EntityType.CONCEPT,
    "place": EntityType.PLACE,
    "location": EntityType.PLACE,
    "city": EntityType.PLACE,
    "country": EntityType.PLACE,
    "region": EntityType.PLACE,
    "event": EntityType.EVENT,
    "meeting": EntityType.EVENT,
    "milestone": EntityType.EVENT,
    "task": EntityType.TASK,
    "goal": EntityType.GOAL,
    "agent": EntityType.AI_AGENT,
    "bot": EntityType.AI_AGENT,
    "skill": EntityType.SKILL,
    "entity": EntityType.THING,
    "thing": EntityType.THING,
    "document": EntityType.DOCUMENT,
    "file": EntityType.DOCUMENT,
    "article": EntityType.DOCUMENT,
    "note": EntityType.DOCUMENT,
    "decision": EntityType.DECISION,
    # Possessions (ENTI asset import)
    "belonging": EntityType.BELONGING,
    "possession": EntityType.BELONGING,
    "item": EntityType.BELONGING,
    "asset": EntityType.BELONGING,
    "item_abstract": EntityType.ITEM_ABSTRACT,
    "category": EntityType.CATEGORY,
}


def resolve_entity_type(raw: str) -> EntityType:
    """Convert a raw type string to EntityType, with fallback."""
    try:
        return EntityType(raw)
    except ValueError:
        return LEGACY_TYPE_MAP.get(raw.lower(), EntityType.THING)


def is_subtype(child: EntityType, parent: EntityType) -> bool:
    """Check if child is a subtype of parent (or equal).

    Only THING is a universal parent. Group membership (agent, artifact, etc.)
    does NOT make members subtypes of each other — person is not a subtype of
    organization, even though both are in the 'agent' group.
    """
    if child == parent or parent == EntityType.THING:
        return True
    return False


# ── Epistemic Status ──


class EpistemicStatus(str, Enum):
    """How justified is this piece of knowledge?

    Orthogonal to authority (who said it). A user can state something uncertain,
    and an agent can observe something verified.

    Phase 6 (Memory Dreaming) addition: ``REJECTED_HYPOTHESIS`` is the
    counterfactual layer — facts the agent considered and explicitly
    rejected, with the evidence that defeated them. This is *not*
    just "wrong, ignore it" — it's "the agent's intellectual history
    of considered-and-discarded ideas". Storing rejected hypotheses
    lets the agent answer questions like "I used to think X but
    here's why I changed my mind" and prevents re-adopting a
    hypothesis the evidence has already defeated.
    """

    VERIFIED = "verified"
    BELIEVED = "believed"
    UNCERTAIN = "uncertain"
    CONTESTED = "contested"
    SUPERSEDED = "superseded"
    RETRACTED = "retracted"
    REJECTED_HYPOTHESIS = "rejected_hypothesis"


# ── Knowledge Types ──


class KnowledgeType(str, Enum):
    """What kind of knowledge this is. Determines how it should be used."""

    DECLARATIVE = "declarative"
    EPISODIC = "episodic"
    PROCEDURAL = "procedural"
    NORMATIVE = "normative"
    INTENTIONAL = "intentional"


# ── Predicate Definitions ──


class Cardinality(str, Enum):
    ONE = "one"
    MANY = "many"


@dataclass(frozen=True)
class PredicateDef:
    """Formal definition of a predicate."""

    name: str
    domain: frozenset[EntityType]
    range: frozenset[EntityType] | None  # None = literal value
    inverse: str | None = None
    cardinality: Cardinality = Cardinality.MANY
    knowledge_type: KnowledgeType = KnowledgeType.DECLARATIVE
    temporal: bool = False
    implies: tuple[str, ...] = ()
    description: str = ""
    aliases: tuple[str, ...] = ()
    # Adopted from a gap with a name only: the YAML entry has neither a
    # domain nor a range. ``range`` is None for it, as for a deliberate
    # literal predicate, and this is what tells the two apart.
    stub: bool = False


@dataclass
class InferenceRule:
    """When a triple with if_predicate is added, create a triple with then_predicate."""

    name: str
    if_predicate: str
    then_predicate: str
    swap: bool = False  # if True, swap subject and object


# ── Ontology State (module-level, loaded once) ──

PREDICATES: dict[str, PredicateDef] = {}
# alias (LLM/skill synonym) → canonical predicate name. Populated from the
# YAML `aliases:` on each predicate. Lets the deep/REM dream skills' natural
# vocabulary (`working_on`, `has_long_term_goal`, …) resolve to a real
# predicate (`works_on`, `has_goal`) instead of the `related_to` catch-all —
# so the E1 neocortical gate keeps them. Resolution happens in validate_triple,
# whose normalized_predicate becomes the effective predicate every downstream
# lookup uses, so aliases collapse to ONE canonical edge (no query fragmentation).
PREDICATE_ALIASES: dict[str, str] = {}
INFERENCE_RULES: list[InferenceRule] = []
_loaded_from: str | None = None  # tracks where ontology was loaded from

# One load at a time. Readers do not take it: a load swaps the vocabulary in
# place and never leaves it empty (see load_from_yaml).
_LOCK = threading.RLock()

# The vault file this process was asked to load, and what it looked like
# then. Three processes (web, worker, scheduler) each hold their own copy of
# the vocabulary; a change written by one, or typed into the file by hand,
# reaches the others because each compares the file with this before it
# reads the vocabulary (refresh_if_changed).
_watched_skills_dir: str | None = None
_watched_path: Path | None = None
_watched_sig: tuple[int, int] | None = None  # (mtime_ns, size); None = not there
_last_refresh_check = 0.0
# How often the file is looked at. validate_triple is on the add_triple hot
# path, so the check is one stat at most this often, never one per fact.
_REFRESH_INTERVAL_S = 2.0  # arch:deterministic — a stat throttle, not a decision threshold
_fallback_counts: dict[str, int] = {}  # tracks predicates that fell back to related_to


# ── YAML Loading ──


def _resolve_domain_range(items: list[str] | None) -> frozenset[EntityType] | None:
    """Convert YAML domain/range list to frozenset of EntityType.

    Items can be:
    - Entity type IDs: "person", "organization"
    - Group names: "agent", "artifact", "abstract", "any"
    - null → literal-valued predicate (range only)
    """
    if items is None:
        return None

    types: set[EntityType] = set()
    for item in items:
        item_lower = item.lower()
        # Check if it's a group name
        if item_lower in ENTITY_GROUPS:
            types.update(ENTITY_GROUPS[item_lower])
        else:
            # Try as entity type
            try:
                types.add(EntityType(item_lower))
            except ValueError:
                # Try legacy mapping
                if item_lower in LEGACY_TYPE_MAP:
                    types.add(LEGACY_TYPE_MAP[item_lower])
                else:
                    log.warning("Unknown entity type in ontology YAML: '%s'", item)

    return frozenset(types) if types else frozenset(ALL_TYPES)


def load_from_yaml(yaml_path: Path) -> bool:
    """Load ontology from YAML file. Returns True if successful."""
    global _loaded_from

    try:
        import yaml
    except ImportError:
        log.warning("PyYAML not installed — cannot load ontology YAML")
        return False

    if not yaml_path.exists():
        log.debug("Ontology YAML not found at %s", yaml_path)
        return False

    try:
        data = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except Exception as e:
        log.warning("Failed to parse ontology YAML: %s", e)
        return False

    if not isinstance(data, dict):
        log.warning("Ontology YAML root must be a dict")
        return False

    # Load entity type aliases from YAML into LEGACY_TYPE_MAP
    for etype_def in data.get("entity_types", []):
        eid = etype_def.get("id", "")
        for alias in etype_def.get("aliases", []):
            if alias.lower() not in LEGACY_TYPE_MAP:
                resolved = resolve_entity_type(eid)
                LEGACY_TYPE_MAP[alias.lower()] = resolved

    # Built aside, then swapped in below: a reader in another thread sees
    # the old vocabulary or the new one, never an empty one. (Clearing first
    # made `if not PREDICATES: load_ontology()` in a reader replace a vault's
    # vocabulary with the shipped one in the middle of a reload.)
    predicates: dict[str, PredicateDef] = {}
    predicate_aliases: dict[str, str] = {}
    for pred_def in data.get("predicates", []):
        name = pred_def.get("name", "")
        if not name:
            continue

        domain = _resolve_domain_range(pred_def.get("domain"))
        range_ = _resolve_domain_range(pred_def.get("range"))

        raw_aliases = pred_def.get("aliases") or []
        aliases = tuple(
            a.strip().lower() for a in raw_aliases
            if isinstance(a, str) and a.strip()
        )
        for alias in aliases:
            # A canonical name always wins over an alias mapping (an alias must
            # never shadow a real predicate); first-writer-wins between aliases.
            if alias not in predicate_aliases:
                predicate_aliases[alias] = name

        kt_str = pred_def.get("knowledge_type", "declarative")
        try:
            kt = KnowledgeType(kt_str)
        except ValueError:
            kt = KnowledgeType.DECLARATIVE

        card_str = pred_def.get("cardinality", "many")
        try:
            card = Cardinality(card_str)
        except ValueError:
            card = Cardinality.MANY

        predicates[name] = PredicateDef(
            name=name,
            domain=domain or frozenset(ALL_TYPES),
            range=range_,
            inverse=pred_def.get("inverse"),
            cardinality=card,
            knowledge_type=kt,
            temporal=bool(pred_def.get("temporal", False)),
            description=pred_def.get("description", ""),
            aliases=aliases,
            stub="domain" not in pred_def and "range" not in pred_def,
        )

    # A real predicate name must never be shadowed by an alias mapping (that
    # would silently rewrite it to a different canonical). Drop any such alias.
    for real_name in list(predicates):
        predicate_aliases.pop(real_name, None)

    # Load inference rules
    inference_rules: list[InferenceRule] = []
    for rule_def in data.get("inference_rules", []):
        if_clause = rule_def.get("if", {})
        then_clause = rule_def.get("then", {})
        if not if_clause.get("predicate") or not then_clause.get("predicate"):
            continue
        inference_rules.append(InferenceRule(
            name=rule_def.get("name", ""),
            if_predicate=if_clause["predicate"],
            then_predicate=then_clause["predicate"],
            swap=bool(then_clause.get("swap", False)),
        ))

    _swap_in(predicates, predicate_aliases, inference_rules)
    _loaded_from = str(yaml_path)
    log.debug("Ontology loaded from YAML: %d predicates, %d inference rules",
             len(PREDICATES), len(INFERENCE_RULES))
    return True


def load_ontology(skills_dir: str | Path | None = None) -> None:
    """Load ontology from skills config YAML, falling back to defaults.

    Search order:
    1. skills_dir/_meta/ontology/config/ontology.yaml (user's vault)
    2. defaults/skills/_meta/ontology/config/ontology.yaml (shipped defaults)
    3. Hardcoded fallback (always works, no YAML needed)
    """
    global _watched_skills_dir, _watched_path, _watched_sig

    with _LOCK:
        if skills_dir:
            yaml_path = Path(skills_dir) / "_meta" / "ontology" / "config" / "ontology.yaml"
            # What the file looks like is noted BEFORE it is read: a write that
            # lands during the read then shows as a change at the next check.
            _watched_skills_dir, _watched_path = str(skills_dir), yaml_path
            _watched_sig = _file_signature(yaml_path)
            if load_from_yaml(yaml_path):
                return
        else:
            # Loaded with no vault named: there is no file of the user's to watch.
            _watched_skills_dir = _watched_path = _watched_sig = None

        shipped = shipped_ontology_path()
        if shipped is not None and load_from_yaml(shipped):
            return

        # Hardcoded fallback — always works
        _load_hardcoded_defaults()


def shipped_ontology_path() -> Path | None:
    """The ontology file that comes with AgntSpace, in a checkout or an
    installed package. (Until 2026-11-10 this was a path counted up from this
    file, which exists only in a checkout: a packaged install that could not
    read the vault's file fell straight through to the built-in set.)"""
    try:
        from agntspace.infra.language_patterns import _find_defaults_dir

        defaults = _find_defaults_dir()
    except Exception:
        defaults = None
    if defaults is None:
        return None
    path = defaults / "skills" / "_meta" / "ontology" / "config" / "ontology.yaml"
    return path if path.is_file() else None


def shipped_predicate_definitions() -> dict[str, dict]:
    """Each predicate the shipped ontology defines, as written in its YAML.

    A vault's own file is never overwritten by an upgrade, so a predicate
    added to the shipped file reaches an existing vault only when something
    offers it. The gap detector reads this to offer the shipped definition,
    not a name-only stub, when such a predicate turns up as a gap."""
    path = shipped_ontology_path()
    if path is None:
        return {}
    try:
        import yaml

        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        log.debug("shipped ontology unreadable", exc_info=True)
        return {}
    out: dict[str, dict] = {}
    for entry in (data.get("predicates") or []) if isinstance(data, dict) else []:
        if isinstance(entry, dict) and entry.get("name"):
            out[str(entry["name"])] = dict(entry)
    return out


def vault_skills_dir(vault) -> Path | None:
    """Where a vault keeps its skills, or None when it has none. The ONE
    place this is worked out: the graph's boot load, the reload route and the
    service all ask here. (The reload route used to join ``skills`` onto the
    vault's internal folder, a path that does not exist, so it reloaded the
    shipped ontology over the vault's.)"""
    if vault is None:
        return None
    try:
        paths = getattr(vault, "paths", None)
        found = paths.resolve("system/skills") if paths else Path(vault.vault_dir) / "system" / "skills"
    except Exception:
        return None
    return found if found.exists() else None


def _file_signature(path: Path) -> tuple[int, int] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    return (st.st_mtime_ns, st.st_size)


def _swap_in(
    predicates: dict[str, PredicateDef],
    aliases: dict[str, str],
    rules: list[InferenceRule],
) -> None:
    """Replace the loaded vocabulary IN PLACE (other modules hold these
    objects by reference), adding before removing so it is never empty."""
    PREDICATES.update(predicates)
    for name in [n for n in list(PREDICATES) if n not in predicates]:
        del PREDICATES[name]
    PREDICATE_ALIASES.update(aliases)
    for alias in [a for a in list(PREDICATE_ALIASES) if a not in aliases]:
        del PREDICATE_ALIASES[alias]
    INFERENCE_RULES[:] = rules


def refresh_if_changed(*, force: bool = False) -> bool:
    """Reload the vocabulary when the vault's file has changed since this
    process loaded it. Returns True when it reloaded.

    Called before every read of the vocabulary. It costs one ``stat`` at most
    every ``_REFRESH_INTERVAL_S`` seconds; ``force`` looks now.

    Two cases keep what is loaded, on purpose:
      * the file is gone (a vanished file is not a new definition), and
      * the changed file does not parse (a typo in a hand edit must not
        swap a working vocabulary for the shipped one). It is logged once
        and looked at again when the file changes again.
    """
    global _last_refresh_check, _watched_sig

    path = _watched_path
    if path is None:
        return False
    now = time.monotonic()
    if not force and now - _last_refresh_check < _REFRESH_INTERVAL_S:
        return False
    _last_refresh_check = now
    sig = _file_signature(path)
    if sig is None or sig == _watched_sig:
        return False
    with _LOCK:
        if path != _watched_path or sig == _watched_sig:
            return False  # another thread did it, or the watch moved
        before = len(PREDICATES)
        _watched_sig = sig
        if not load_from_yaml(path):
            log.warning(
                "Ontology file %s changed but could not be read; keeping the "
                "%d predicates already loaded", path, before,
            )
            return False
        for name in [p for p in list(_fallback_counts) if p in PREDICATES or p in PREDICATE_ALIASES]:
            del _fallback_counts[name]
        log.info(
            "Ontology reloaded from changed file %s: %d predicates (was %d)",
            path, len(PREDICATES), before,
        )
        return True


def _load_hardcoded_defaults() -> None:
    """Hardcoded predicate definitions — fallback when no YAML is available."""
    global _loaded_from

    _ALL = frozenset(ALL_TYPES)
    _AGENTS = frozenset(AGENT_TYPES)
    _PERSONS = frozenset({EntityType.PERSON})
    _ORGS = frozenset({EntityType.ORGANIZATION})
    _ARTIFACTS = frozenset(ARTIFACT_TYPES)
    _TASKS = frozenset({EntityType.TASK})
    _GOALS = frozenset({EntityType.GOAL})
    _PLACES = frozenset({EntityType.PLACE})

    predicates: dict[str, PredicateDef] = {}
    defs = [
        ("works_at", _PERSONS, _ORGS, "employs", Cardinality.ONE),
        ("employs", _ORGS, _PERSONS, "works_at", Cardinality.MANY),
        ("reports_to", _PERSONS, _PERSONS, "manages", Cardinality.ONE),
        ("manages", _PERSONS, _PERSONS, "reports_to", Cardinality.MANY),
        ("knows", _AGENTS, _AGENTS, None, Cardinality.MANY),
        ("collaborates_with", _AGENTS, _AGENTS, None, Cardinality.MANY),
        ("founded", _PERSONS, _ORGS, None, Cardinality.MANY),
        ("member_of", _AGENTS, frozenset({EntityType.ORGANIZATION, EntityType.PROJECT}), None, Cardinality.MANY),
        ("created", _AGENTS, _ARTIFACTS, None, Cardinality.MANY),
        ("owns", _AGENTS, frozenset(ARTIFACT_TYPES | {EntityType.PLACE}), None, Cardinality.MANY),
        ("assigned_to", _TASKS, _AGENTS, "works_on", Cardinality.MANY),
        ("works_on", _AGENTS, _ARTIFACTS, "assigned_to", Cardinality.MANY),
        ("status_is", _ALL, None, None, Cardinality.ONE),
        ("deadline_is", _ARTIFACTS, None, None, Cardinality.ONE),
        # Calendar v2 personal dates. Present in the fallback because
        # record_person_date validates against PREDICATES before writing — if
        # the YAML is unreadable, a birthday the user just stated would be
        # silently rejected, which is the one outcome that feature exists to
        # prevent. `None` range = literal value (see deadline_is above).
        ("has_birthday", _PERSONS, None, None, Cardinality.ONE),
        ("has_anniversary", _PERSONS, None, None, Cardinality.MANY),
        ("prefers", _AGENTS, _ALL, None, Cardinality.MANY),
        ("decided", _AGENTS, None, None, Cardinality.MANY),
        ("is_a", _ALL, _ALL, None, Cardinality.MANY),
        ("part_of", _ALL, _ALL, "has_part", Cardinality.MANY),
        ("has_part", _ALL, _ALL, "part_of", Cardinality.MANY),
        ("has_goal", _AGENTS, _GOALS, None, Cardinality.MANY),
        ("interested_in", _AGENTS, frozenset(ABSTRACT_TYPES | ARTIFACT_TYPES), None, Cardinality.MANY),
        ("located_in", _ALL, _PLACES, None, Cardinality.ONE),
        ("uses", _AGENTS, frozenset({EntityType.CONCEPT, EntityType.SKILL, EntityType.DOCUMENT}), None, Cardinality.MANY),
        ("related_to", _ALL, _ALL, None, Cardinality.MANY),
    ]
    for name, domain, range_, inverse, card in defs:
        kt = KnowledgeType.DECLARATIVE
        if name in ("prefers", "decided"):
            kt = KnowledgeType.NORMATIVE
        elif name == "has_goal":
            kt = KnowledgeType.INTENTIONAL
        predicates[name] = PredicateDef(
            name=name, domain=domain, range=range_,
            inverse=inverse, cardinality=card, knowledge_type=kt,
        )

    _swap_in(predicates, {}, [])  # the degraded fallback carries no aliases or rules
    _loaded_from = "hardcoded"
    log.debug("Ontology loaded from hardcoded defaults: %d predicates", len(PREDICATES))


# ── Validation ──


@dataclass
class ValidationResult:
    """Result of validating a triple against the ontology."""

    valid: bool
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    normalized_predicate: str | None = None
    contradiction: dict | None = None


def validate_triple(
    predicate: str,
    subject_type: EntityType,
    object_type: EntityType | None,
    is_literal: bool = False,
    *,
    strict: bool = False,
) -> ValidationResult:
    """Validate a triple against the ontology schema.

    When *strict* is True, domain/range violations are **errors** that
    set ``valid=False`` — the caller should reject the triple.  When
    False (default, backward-compatible), violations are **warnings**
    and ``valid`` stays True.

    Unknown predicates are always normalized to ``related_to`` regardless
    of strict mode — this is a predicate vocabulary gap, not a type error.
    """
    # Loaded, and current with the vault's file (see refresh_if_changed)
    _ensure_loaded()

    # Resolve a skill/LLM synonym to its canonical predicate BEFORE the lookup
    # (e.g. `working_on` → `works_on`). The canonical name becomes the
    # normalized_predicate, so the stored edge — and every downstream lookup /
    # inference — uses the one canonical form. An unaliased predicate is
    # unchanged.
    canonical = PREDICATE_ALIASES.get(predicate, predicate) if predicate else predicate
    result = ValidationResult(valid=True, normalized_predicate=canonical)

    pred_def = PREDICATES.get(canonical)
    was_normalized = False
    if not pred_def:
        # Track this fallback for ontology evolution
        _fallback_counts[predicate] = _fallback_counts.get(predicate, 0) + 1
        result.warnings.append(
            f"Unknown predicate '{predicate}' — mapped to 'related_to'. "
            f"Known predicates: {', '.join(sorted(PREDICATES.keys()))}"
        )
        result.normalized_predicate = "related_to"
        pred_def = PREDICATES.get("related_to")
        was_normalized = True
        if not pred_def:
            return result

    # Skip domain/range checks for normalized predicates — the fallback
    # to related_to already degraded the triple, double-penalizing by
    # also rejecting on the fallback's schema is too aggressive.
    if was_normalized:
        return result

    # Check domain.
    # THING and CONCEPT are treated as "untyped" — they pass domain/range
    # checks because callers often don't know the entity's real type yet.
    _untyped = UNTYPED_ENTITY_TYPES
    if (
        subject_type not in pred_def.domain
        and subject_type not in _untyped
        and not any(u in pred_def.domain for u in _untyped)
    ):
        domain_ok = any(is_subtype(subject_type, d) for d in pred_def.domain)
        if not domain_ok:
            domain_names = ", ".join(t.value for t in pred_def.domain)
            msg = (
                f"Subject type '{subject_type.value}' not in domain of '{predicate}' "
                f"(expected: {domain_names})"
            )
            if strict:
                result.errors.append(msg)
                result.valid = False
            else:
                result.warnings.append(msg)

    # Check range
    if is_literal:
        # Literals are commonly used as untyped string values (e.g.
        # "has_goal" with "Launch product" as a description rather than
        # a registered goal entity). Always warn, never hard-reject —
        # the value is still useful even if it's not a typed entity.
        if (
            pred_def.range is not None
            and EntityType.THING not in pred_def.range
        ):
            result.warnings.append(
                f"Predicate '{predicate}' expects entity object, got literal"
            )
    elif object_type and pred_def.range is not None:
        if (
            object_type not in pred_def.range
            and object_type not in _untyped
            and not any(u in pred_def.range for u in _untyped)
        ):
            range_ok = any(is_subtype(object_type, r) for r in pred_def.range)
            if not range_ok:
                range_names = ", ".join(t.value for t in pred_def.range)
                msg = (
                    f"Object type '{object_type.value}' not in range of '{predicate}' "
                    f"(expected: {range_names})"
                )
                if strict:
                    result.errors.append(msg)
                    result.valid = False
                else:
                    result.warnings.append(msg)

    return result


# ── Inference ──


def get_inferences(predicate: str) -> list[InferenceRule]:
    """Get all inference rules triggered by a predicate."""
    refresh_if_changed()
    if not INFERENCE_RULES:
        return []
    return [r for r in INFERENCE_RULES if r.if_predicate == predicate]


# ── Query functions ──


def _ensure_loaded() -> None:
    """Loaded, and current: load when nothing is loaded yet, then pick up
    a change to the vault's file. Every read of the vocabulary starts here.
    """
    if not PREDICATES:
        with _LOCK:
            if not PREDICATES:  # a load may have finished while we waited
                load_ontology()
        return
    refresh_if_changed()


def get_predicate(name: str) -> PredicateDef | None:
    _ensure_loaded()
    return PREDICATES.get(name)


def get_inverse(predicate: str) -> str | None:
    _ensure_loaded()
    pred_def = PREDICATES.get(predicate)
    return pred_def.inverse if pred_def else None


def is_single_cardinality(predicate: str) -> bool:
    _ensure_loaded()
    pred_def = PREDICATES.get(predicate)
    return pred_def.cardinality == Cardinality.ONE if pred_def else False


def get_knowledge_type(predicate: str) -> KnowledgeType:
    _ensure_loaded()
    pred_def = PREDICATES.get(predicate)
    return pred_def.knowledge_type if pred_def else KnowledgeType.DECLARATIVE


def list_predicates() -> list[dict]:
    """List all predicates with definitions (for LLM prompts and UI)."""
    _ensure_loaded()
    result = []
    for name, p in sorted(PREDICATES.items()):
        result.append({
            "name": name,
            "domain": [t.value for t in sorted(p.domain, key=lambda x: x.value)],
            "range": [t.value for t in sorted(p.range, key=lambda x: x.value)] if p.range else ["literal"],
            "inverse": p.inverse,
            "cardinality": p.cardinality.value,
            "knowledge_type": p.knowledge_type.value,
            "description": p.description,
        })
    return result


def build_extraction_prompt() -> str:
    """Build the predicate vocabulary section for LLM extraction prompts.

    Generated dynamically from loaded ontology — never hardcoded.
    """
    _ensure_loaded()

    lines = []
    for name, p in sorted(PREDICATES.items()):
        if name == "related_to":
            continue  # show last as fallback
        if p.stub:
            # Nothing is known about it but its name. It used to be shown as
            # "any → literal" with the gap detector's own sentence for a
            # description, which told the model the object is a plain value.
            lines.append(f"- {name} (any → any, not yet defined)")
            continue
        domain = _format_types(p.domain)
        if p.range is None:
            range_ = "literal"
        else:
            range_ = _format_types(p.range)
        inv = f", inverse: {p.inverse}" if p.inverse else ""
        card = ", exclusive" if p.cardinality == Cardinality.ONE else ""
        lines.append(f"- {name} ({domain} → {range_}{inv}{card}): {p.description}")

    lines.append("- related_to (any → any, last resort): Generic relationship")

    # Entity types
    type_lines = []
    for group_name, types in sorted(ENTITY_GROUPS.items()):
        if group_name == "any":
            continue
        type_names = ", ".join(
            t.value for t in sorted(types, key=lambda x: x.value) if t not in NON_ENTITY_TYPES
        )
        if type_names:
            type_lines.append(f"- {group_name}: {type_names}")
    # `thing` is in no group, and it is what the answer schema allows when
    # nothing else fits. The prompt never offered it.
    type_lines.append(f"- other: {EntityType.THING.value} (when no type above fits)")

    return (
        "Predicate vocabulary (use these — each has defined domain→range):\n"
        + "\n".join(lines)
        + "\n\nEntity types:\n"
        + "\n".join(type_lines)
        + "\n- literal: for dates, statuses, and other values"
    )


def _format_types(types: frozenset[EntityType]) -> str:
    """Format a set of types concisely for prompt display."""
    if types == frozenset(ALL_TYPES):
        return "any"
    # Check if it matches a group exactly
    for group_name, group_types in ENTITY_GROUPS.items():
        if types == group_types and group_name != "any":
            return group_name
    return "|".join(t.value for t in sorted(types, key=lambda x: x.value))


_PREDICATE_NAME = re.compile(r"^[a-z][a-z0-9_]{1,63}$")  # arch:deterministic — identifier grammar


# Entity types that mean "type not known yet". The write gate lets them
# pass any predicate's subject/object check, and the health read counts an
# entity of one of them as untyped. One definition for both.
UNTYPED_ENTITY_TYPES: frozenset[EntityType] = frozenset({EntityType.THING, EntityType.CONCEPT})


# A wiki page type, not an entity: the graph deliberately registers no entity
# of this type (a source summary is a file about a source). It stays in the
# enum because stored data and the retype API can still carry it.
NON_ENTITY_TYPES: frozenset[EntityType] = frozenset({EntityType.SOURCE_SUMMARY})


def entity_type_names(*, assignable_only: bool = False) -> list[str]:
    """Every entity type id, in declaration order. THE list.

    Before 2026-11-10 some twenty places typed their own copy, most of them
    the same thirteen names, so four types the ontology defines (and the
    extraction prompt offered) could never be assigned by a model: the
    schema it had to answer in did not allow them. A schema, a parser or a
    prompt that needs the types asks here.

    ``assignable_only`` leaves out :data:`NON_ENTITY_TYPES`: use it for
    anything a model or a user picks an entity's type from.
    """
    return [
        t.value for t in EntityType
        if not (assignable_only and t in NON_ENTITY_TYPES)
    ]


def build_predicate_menu() -> str:
    """The predicate vocabulary, one short line each: ``name (subject type →
    object type)``. For prompts that pay for every token on every call
    (knowledge-base ingest); :func:`build_extraction_prompt` is the long
    form with descriptions and the entity types."""
    _ensure_loaded()
    lines = []
    for name, p in sorted(PREDICATES.items()):
        if name == "related_to":
            continue
        if p.stub:
            lines.append(f"- {name} (any → any)")
            continue
        range_ = "literal" if p.range is None else _format_types(p.range)
        lines.append(f"- {name} ({_format_types(p.domain)} → {range_})")
    lines.append("- related_to (only with a proposed relationship, see below)")
    return "\n".join(lines)


def predicate_takes_literal(name: str) -> bool:
    """Whether the predicate's object is a plain value (a date, a role, a
    status) rather than an entity."""
    _ensure_loaded()
    pred = PREDICATES.get(PREDICATE_ALIASES.get(name, name))
    return bool(pred) and not pred.stub and pred.range is None


def resolve_predicate_filter(predicates) -> tuple[list[str], list[str]]:
    """Predicate names asked for in a READ, as the names facts are stored
    under: another name becomes its predicate, spaces and hyphens become
    underscores. Returns ``(canonical, unknown)``; ``unknown`` are the names
    the ontology does not define (a read still looks for them: old facts may
    carry a name that was removed since, and saying which names are unknown
    is what tells the caller why nothing came back)."""
    _ensure_loaded()
    canonical: list[str] = []
    unknown: list[str] = []
    for raw in predicates or []:
        name = str(raw or "").strip().lower().replace(" ", "_").replace("-", "_")
        if not name:
            continue
        name = PREDICATE_ALIASES.get(name, name)
        if name not in PREDICATES and name not in unknown:
            unknown.append(name)
        if name not in canonical:
            canonical.append(name)
    return canonical, unknown


def resolve_type_filter(types) -> tuple[set[str] | None, list[str]]:
    """Entity types asked for in a READ, as the set of type ids that match.

    A token may be a type (``person``), another name of one (``company``),
    a group (``agent`` = person, organization, ai_agent) or ``literal`` (a
    plain value, which has no entity). Returns ``(allowed, unknown)``;
    ``allowed`` is None when nothing was asked for. An unknown token is
    reported, never read as ``thing``."""
    _ensure_loaded()
    tokens = [str(t or "").strip().lower() for t in (types or [])]
    tokens = [t for t in tokens if t]
    if not tokens:
        return None, []
    allowed: set[str] = set()
    unknown: list[str] = []
    for token in tokens:
        if token == "literal":
            allowed.add("literal")
        elif token in ENTITY_GROUPS:
            allowed.update(t.value for t in ENTITY_GROUPS[token])
        elif token in LEGACY_TYPE_MAP:
            allowed.add(LEGACY_TYPE_MAP[token].value)
        else:
            try:
                allowed.add(EntityType(token).value)
            except ValueError:
                if token not in unknown:
                    unknown.append(token)
    return allowed, unknown


def normalize_predicate_name(raw: object) -> str | None:
    """A predicate name as it may be stored: lowercase ASCII snake_case, or
    None when ``raw`` cannot be one. Spaces and hyphens become underscores,
    so a model's "would receive" is read as ``would_receive``; a sentence or
    a non-ASCII phrase is not a name and is refused."""
    if not isinstance(raw, str):
        return None
    name = re.sub(r"[\s\-]+", "_", raw.strip().lower()).strip("_")
    return name if _PREDICATE_NAME.match(name) else None


def predicate_names() -> list[str]:
    """Every defined predicate, sorted, the catch-all last: the closed list a
    model chooses from."""
    _ensure_loaded()
    names = sorted(n for n in PREDICATES if n != "related_to")
    return [*names, "related_to"] if "related_to" in PREDICATES else names


def get_loaded_from() -> str | None:
    """Return where ontology was loaded from (for diagnostics)."""
    return _loaded_from


def get_fallback_report(min_count: int = 1) -> list[dict]:
    """Get predicates that fell back to related_to, sorted by frequency.

    These are candidates for new predicate definitions.
    """
    return sorted(
        [{"predicate": p, "count": c} for p, c in _fallback_counts.items() if c >= min_count],
        key=lambda x: x["count"],
        reverse=True,
    )


def clear_fallback_counts() -> None:
    """Reset fallback counters (e.g., after adding new predicates)."""
    _fallback_counts.clear()


def discard_fallback(predicate: str) -> None:
    """Drop ONE predicate's in-memory fallback count (signal dismissal).

    Pairs with ``ontology_fallbacks.resolve_predicates`` on the durable table:
    a dismissed signal must not linger in this process's un-flushed deltas, or
    the merged report re-shows it until the next flush. Counts re-accumulate
    from zero if the extractor produces the predicate again — dismissal is a
    "not worth a predicate right now", not a permanent mute.
    """
    _fallback_counts.pop(predicate, None)


def drain_fallback_counts() -> dict[str, int]:
    """Return the counts accumulated since the last drain, and reset.

    The delta primitive behind the durable flush (``memory.ontology_fallbacks``).
    Draining rather than reading-and-keeping is what lets three processes
    ADD their contributions into one true cross-process total instead of
    each overwriting the others.

    Sync + non-blocking by design: this counter sits behind
    ``validate_triple`` on the ``add_triple`` hot path, so it must never
    touch the DB itself. The caller owns the (async) write.
    """
    drained = dict(_fallback_counts)
    _fallback_counts.clear()
    return drained


def merge_fallback_counts(counts: dict[str, int]) -> None:
    """Add counts back into the in-memory counter.

    Used to restore drained deltas when a durable flush FAILS — the signal
    is deferred to the next flush rather than silently lost.
    """
    for predicate, delta in (counts or {}).items():
        if not predicate or delta <= 0:
            continue
        _fallback_counts[predicate] = _fallback_counts.get(predicate, 0) + int(delta)


def reload_ontology(skills_dir: str | Path | None = None) -> dict:
    """Force-reload ontology from YAML. Returns status.

    Called after the agent writes new predicates to ontology.yaml.
    Clears fallback counts for predicates that are now defined.
    """
    with _LOCK:
        old_count = len(PREDICATES)
        load_ontology(skills_dir)
        new_count = len(PREDICATES)

        # Clear fallback counts for predicates that now exist, by name or as
        # another name of one (an alias resolves before the lookup, so it can
        # never be counted again and would sit in the list until a restart)
        resolved = [p for p in list(_fallback_counts.keys()) if p in PREDICATES or p in PREDICATE_ALIASES]
        for p in resolved:
            del _fallback_counts[p]

    return {
        "reloaded": True,
        "source": _loaded_from,
        "predicates": new_count,
        "added": new_count - old_count,
        "resolved_fallbacks": resolved,
    }
