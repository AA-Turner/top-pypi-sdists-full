"""Knowledge graph — SPO triples + wiki-link extraction from vault files.

Two separate graphs:
1. Wiki-link graph (undirected): [[entities]] parsed from markdown files.
   Captures co-occurrence — "these things are mentioned together."
2. SPO graph (directed): structured subject-predicate-object facts with
   authority, epistemic status, decay. Captures meaning — "this relates to that how."

Both use the unified EntityRegistry as the canonical entity source.
Triples are validated against the Ontology schema at insertion time.
Contradiction detection prevents conflicting single-cardinality facts.
"""

from __future__ import annotations

import copy
import html
import json
import logging
import os
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.memory.build_index import (
    BuildIndex,
    FileContribution,
    FileStat,
)
from agntspace.memory.entity_registry import _ENTITIES_PATH, EntityRegistry, _slugify
from agntspace.memory.ontology import (
    AUTHORITY_WEIGHTS,
    EntityType,
    EpistemicStatus,
    build_extraction_prompt,
    entity_type_names,
    get_inferences,
    get_inverse,
    get_knowledge_type,
    get_predicate,
    is_single_cardinality,
    load_ontology,
    resolve_entity_type,
    resolve_predicate_filter,
    resolve_type_filter,
    validate_triple,
)
from agntspace.memory.triple_index import TripleIndex

from . import (
    _graph_lite as nx,  # 2026-04-28: replaced networkx (BSD-3) with stdlib lite module — same API surface, MIT-licensed by being our own code
)

if TYPE_CHECKING:
    from agntspace.llm.base import LLMProvider
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

from agntspace.memory.provenance import is_agent_authored_source

log = logging.getLogger(__name__)

WIKI_LINK_PATTERN = re.compile(r"\[\[([^\]|]+)(?:\|[^\]]+)?\]\]")

# AUTHORITY_WEIGHTS is imported from ontology (backwards compat)

_TRIPLES_PATH = "memory/graph/triples.json"
_DISMISSED_MERGES_PATH = "memory/graph/dismissed_merges.json"
_BUILD_INDEX_PATH = "memory/graph/build_index.json"  # Phase 3 — see tasks/plan-incremental-graph-build.md
_WIKILINK_INDEX_PATH = "memory/graph/wikilink_index.json"  # Phase 4 — per-file wiki-link snapshot
_WIKILINK_INDEX_SCHEMA_VERSION = 1

# 2026-05-12 perf — Sprint γ.1 structural records on-disk cache.
# ``_collect_structural_records`` walks every wiki .md file and reads
# frontmatter via ``_vault.read`` for every project / goal / task /
# ai_agent path. On Wolf's 1700-file vault this took 30-50 seconds at
# every boot even though the structural files barely change. Per-file
# mtime cache lets the rebuild skip re-reading files that haven't
# changed since last boot — same shape as ``wikilink_index.json``.
_STRUCTURAL_INDEX_PATH = "memory/graph/structural_index.json"
_STRUCTURAL_INDEX_SCHEMA_VERSION = 1
# The ONLY vault roots whose markdown files produce structural overlay records
# (project / goal / task / ai_agent etypes). PROJECT.md + project-scoped tasks
# live under ``projects/``; goals under ``goals/``; agent definitions under
# ``system/agents/``. Mirrors the hardcoded structural rules in
# ``_etype_from_path`` (pass 1) + the ``system/agents/ → ai_agent`` path rule.
# ``_overlay_structural_triples`` discards every other walked file by etype, so
# globbing only these roots is behaviour-preserving (Layer-4, 2026-06-07) —
# locked by tests/unit/memory/test_structural_candidate_roots.py.
_STRUCTURAL_OVERLAY_ROOTS: tuple[str, ...] = ("projects", "goals", "system/agents")  # arch:deterministic — canonical structural-file roots

# ---------------------------------------------------------------------------
# Memory policy — loaded from the memory-consolidate skill config.
#
# Rule 12 Phase 3 migration (2026-04-11): the previously-hardcoded
# constants ``_PATH_ETYPE_RULES``, ``_LINK_BLOCKLIST``,
# ``_KNOWLEDGE_TYPE_HALF_LIVES``, ``_MIN_QUERY_WEIGHT``, and
# ``_MAX_CASCADE_DEPTH`` have all moved to YAML files under
# ``defaults/skills/core/memory-consolidate/config/``:
#
#   decay.yaml       — knowledge_type_half_lives
#   inference.yaml   — path_to_type rules
#   graph-scan.yaml  — link_blocklist
#   retrieval.yaml   — min_query_weight, max_cascade_depth
#
# The KnowledgeGraph instance loads these via its injected
# ``SkillLoader`` (see ``__init__``). A module-level cache ensures
# we read the YAML at most once per process unless the cache is
# explicitly invalidated. The fallback values below are the
# degraded-mode safety nets used only when the skill is missing —
# they mirror the YAML defaults so behavior degrades gracefully
# rather than crashing.
# ---------------------------------------------------------------------------

# Degraded-mode safety nets — used only when the memory-consolidate skill
# is unavailable (no SkillLoader injected, missing config file, malformed
# YAML). The YAML files are the real strategy. See Rule 12.
_FALLBACK_HALF_LIVES: dict[str, int] = {  # arch:deterministic — degraded-mode mirror of decay.yaml; never consulted when the skill config is present, see Rule 12
    "episodic": 30,
    "declarative": 90,
    "procedural": 180,
    "normative": 365,
    "intentional": 120,
}
_FALLBACK_LINK_BLOCKLIST: frozenset[str] = frozenset({  # arch:deterministic — degraded-mode mirror of graph-scan.yaml link_blocklist; structural section labels and template placeholders that exist in every English wiki vault regardless of user preference
    "sources", "links", "backlinks", "link", "source", "references",
    "todo", "note", "see also", "index", "catalog", "contents",
    "open questions", "counter-arguments", "data gaps",
    "wiki-links", "wikilinks", "wiki-link", "wikilink",
    "title", "example", "slug",
    # Owner-as-frame: generic owner labels are prompt-template tokens
    # (``[[USER]]`` in the identity files), never real entities. Filtered
    # from the wikilink graph so they can't materialize as a phantom hub.
    "user", "the user", "the owner", "vault owner", "vault user",
    "current user", "the vault owner",
    "användaren", "ägaren",
    "el usuario", "la usuaria", "el propietario",
})

_FALLBACK_INFRA_BLOCKLIST: frozenset[str] = frozenset({  # arch:deterministic — degraded-mode mirror of graph-scan.yaml infrastructure_entities; the system's own container names, never knowledge entities
    "kb main", "kb-main", "main kb", "wiki", "the wiki", "knowledge base",
    "main knowledge base", "inbox", "vault", "dashboard",
})
_FALLBACK_PATH_ETYPE_RULES: tuple[tuple[str, str], ...] = (  # arch:deterministic — degraded-mode mirror of inference.yaml path_to_type; the two structural rules built into every vault layout
    ("system/agents/", "ai_agent"),
    ("system/skills/", "skill"),
)
_FALLBACK_MIN_QUERY_WEIGHT: float = 0.05  # arch:deterministic — degraded-mode mirror of retrieval.yaml min_query_weight; structural floor on noise rejection
_FALLBACK_MAX_CASCADE_DEPTH: int = 20  # arch:deterministic — degraded-mode mirror of retrieval.yaml max_cascade_depth; structural BFS limit to prevent runaway cascades
_DEFAULT_USER_LABELS: tuple[str, ...] = (  # arch:deterministic — degraded-mode mirror of _meta/user-identity-resolution/config/labels.yaml; generic third-person owner labels aliased to the vault owner so 'user' never becomes a duplicate hub (NEVER the pronouns I/me — ambiguous owner-vs-agent)
    "user", "the user", "current user", "vault user",
    "vault owner", "the owner", "the vault owner",
)
_DEFAULT_OWNER_EGO_PREDICATES: frozenset[str] = frozenset({  # arch:deterministic — owner-as-frame allowlist: the ONLY predicates for which an owner edge is a genuine, sparse, queryable relationship (interpersonal + structural network). All other owner-touching triples (preferences/interests → RELATIONSHIP.md, activity, related_to fallback noise) are frame artifacts, not signal. Predicate names are stable ASCII ontology identifiers (Rule 11)
    "knows", "collaborates_with", "works_with", "reports_to", "manages",
    "mentored", "mentored_by", "founded", "co_founded", "member_of",
    "works_at", "employs", "child_of", "parent_of", "married_to",
    "sibling_of", "partner_of", "friend_of",
    # Structural: the owner's active projects + org memberships are sparse,
    # meaningful, queryable relationships (user-confirmed keep, 2026-06-03).
    "works_on",
})
_OWNER_STRUCTURAL_TARGET_TYPES: dict[str, frozenset[str]] = {  # arch:deterministic — for these owner-ego predicates the edge is kept ONLY when the target is a real structural entity; '(owner, works_on, <document/concept>)' is extraction noise, not a project. Without this, allowlisting works_on re-admits junk targets (slugified skill-file paths, generic terms). Entity-type values are ontology identifiers (Rule 11)
    "works_on": frozenset({"project", "task", "goal"}),
}


# Module-level loader cache for the memory policy. None means "not yet
# loaded". A dict means "loaded; reuse". Invalidated by
# ``invalidate_memory_policy_cache()`` for tests and skill hot-reload.
_memory_policy_cache: dict | None = None
# Module-level reference to the SkillLoader to use when reading the policy.
# Set by KnowledgeGraph.__init__ when constructed with a loader. The
# module-level scope is intentional — multiple KnowledgeGraph instances
# in the same process (rare but possible in tests) all share one cache.
_memory_policy_loader: object | None = None


def _set_memory_policy_loader(loader: object | None) -> None:
    """Install a SkillLoader for module-level memory policy resolution.

    Called by ``KnowledgeGraph.__init__`` so that the module-level
    helpers (``_etype_from_path``, ``_link_blocklist``, etc.) can
    resolve their data without needing the instance. This is the
    bridge between Rule 12 (skills drive strategy) and the existing
    free-function API of this module.
    """
    global _memory_policy_loader, _memory_policy_cache
    _memory_policy_loader = loader
    _memory_policy_cache = None  # any new loader invalidates the old cache


def invalidate_memory_policy_cache() -> None:
    """Force re-read of memory-consolidate config YAMLs on next access.

    Tests call this between cases to avoid cross-test bleed. The skill
    hot-reload path may call this in the future when SKILL.md mtime
    changes are detected (currently a manual call).
    """
    global _memory_policy_cache
    _memory_policy_cache = None


# Temporal-DIGEST document path prefixes (2026-07-09 hairball audit). These
# vault trees are time-organized aggregators — daily memory, journal, EOD
# reports, weekly/monthly summaries, pending memory-updates — that co-mention
# EVERYTHING that happened in a time window. Wikilink co-occurrence inside them
# is NOISE, not a relationship (a receipt merchant and a GPU bought the same day
# are not related). Files under these prefixes contribute NO node, mention, or
# co-mention edge to the graph viz. arch:deterministic — degraded-mode mirror of
# graph-scan.yaml `digest_source_prefixes`; the real vocabulary is user-tunable.
_FALLBACK_DIGEST_PREFIXES: tuple[str, ...] = ("memory/", "journal/")

# PURE-RELATIONSHIP predicates (2026-07-09 receipt-field audit). These express
# ONLY entity-to-entity links — a subject "related_to"/"mentions"/"about" an
# OBJECT ENTITY. A LITERAL object on them (a merchant related_to "476.95 SEK" /
# "2020-05-26" / "possible_duplicate:6804…" / "a5e030855d93" / "Bankkort
# online") is a receipt FIELD, not a relationship — finance-ledger data that
# leaked into the semantic graph via the light-dream capturing receipt chatter.
# UNLIKE is_a / part_of (which legitimately carry literal type-names —
# ``(skill, is_a, "skill")`` / ``(skill, part_of, "core")``) and status_is /
# occurred_at (literal-valued by range), these four NEVER carry a literal. So a
# literal object here — explicit OR a coerced value-shape — is rejected at the
# write gate and swept from legacy data. arch:deterministic — a structural
# ontology property (these predicates' semantics), not a strategy vocabulary.
# Bounds on following a chain of relationships (follow_chain): how many
# steps one question may take, and how many partial paths are carried
# from one step to the next. A cap on work; the answer says when it bit.
_MAX_CHAIN_STEPS = 3  # arch:deterministic — a bound on work, not a judgement
_MAX_CHAIN_FRONTIER = 500  # arch:deterministic — a bound on work, not a judgement

# The entity types an extraction may assign: the ontology's own list
# (ontology.entity_type_names), never a copy. A plain value has no entity,
# so an object may also be "literal".
_SUBJECT_TYPE_CHOICES: list[str] = entity_type_names(assignable_only=True)
_OBJECT_TYPE_CHOICES: list[str] = [*_SUBJECT_TYPE_CHOICES, "literal"]

_PURE_RELATIONSHIP_PREDICATES: frozenset[str] = frozenset({  # arch:deterministic — structural ontology predicate identifiers (these predicates' semantics), not a content strategy
    "related_to", "mentions", "about_entity", "about_concept",
})

# Epistemic statuses that mark a DELIBERATE rejection of a belief — the user
# retracting a dream belief (``reject_dream_belief`` → both status + epistemic
# "retracted") or REM moving a defeated hypothesis to the counterfactual layer
# (``rejected_hypothesis``). A re-encounter of the SAME (subject, predicate,
# object) by an AUTO extractor must NOT silently resurrect these as a fresh
# "believed" fact (the E7 re-learn tombstone); only a user-EXPLICIT
# re-assertion may revive one. ``superseded``/``decayed`` are deliberately
# EXCLUDED — supersession is a newer-fact transition owned by contradiction
# detection, and decay is legitimate re-encounter revival.
_REJECTION_STATUSES: frozenset[str] = frozenset({  # arch:deterministic — epistemic-status identifiers, not a content strategy
    "retracted", "rejected_hypothesis",
})

# Entity types a `sells_category` object can NEVER legitimately be — a retail
# store does not "sell" a person, a document, an organization, a place, an
# event, an agent or a skill. The free-form finance import fuzzy-resolves a
# category string onto a pre-existing entity of these types (a boat model →
# document, a person → person), producing edges like (Bauhaus, sells_category,
# paulius). Kept in sync with finance.graph_fold._NON_CATEGORY_TYPES (the
# write-time gate); this drives sweep Class O (the retroactive clean).
# arch:deterministic — a structural type check, not a content taxonomy.
_NON_CATEGORY_TYPES: frozenset[str] = frozenset({  # arch:deterministic — structural entity-type identifiers (a store can't sell a person/document), not a content taxonomy
    "person", "document", "organization", "place", "event", "ai_agent", "skill",
})


def _is_digest_source(relative: str, prefixes: tuple[str, ...]) -> bool:
    """True when *relative* is a temporal-digest document (see prefixes above).

    Matched on the LOGICAL vault path (``memory/2026/05/memory_2026-05-07.md``,
    ``journal/agnt/eod-report_2026-05-07.md``). Topical sources — ``knowledge/``,
    ``projects/``, ``goals/``, ``finance/`` — never match, so their wikilink
    co-occurrence still builds edges.
    """
    if not relative or not prefixes:
        return False
    low = relative.lower().lstrip("/")
    return low.startswith(prefixes)


# K3 (2026-07-21): confidence multipliers per source_trust value — the
# "downstream provenance" consumer threat-model §9.1 promised. YAML wins
# (inference.yaml `source_trust_confidence:`); this fallback keeps the
# discount alive on a minimal install. `default_untrusted` covers any
# `untrusted_*` label without its own entry.
_FALLBACK_SOURCE_TRUST_CONFIDENCE: dict[str, float] = {  # arch:deterministic — YAML-mirroring boot fallback (inference.yaml source_trust_confidence wins); the engine must apply the security discount even when the skill tree is absent
    "untrusted_web": 0.5,
    "untrusted_email": 0.5,
    "default_untrusted": 0.5,
}


def source_trust_confidence_factor(source_trust: str | None) -> float:
    """Multiplier applied to a triple's confidence at graph-WRITE time
    based on its source file's ``source_trust`` frontmatter (K3).

    Trusted / untagged sources → 1.0 (no change). Untrusted sources
    (the shared ``is_untrusted_source`` predicate — same vocabulary as
    the A9 vault-read re-envelope) → the per-value factor from the
    memory policy, falling back to ``default_untrusted``. The effective
    weight formula is linear in confidence, so the discount propagates
    directly (authority × confidence × epistemic × temporal × …).
    """
    from agntspace.security.prompt_guard import is_untrusted_source
    if not is_untrusted_source(source_trust):
        return 1.0
    stc = _load_memory_policy().get("source_trust_confidence") or {}
    value = str(source_trust or "").strip().lower()
    factor = stc.get(value, stc.get("default_untrusted", 0.5))
    try:
        factor = float(factor)
    except (TypeError, ValueError):
        return 0.5
    return factor if 0.0 < factor <= 1.0 else 0.5


def _load_memory_policy() -> dict:
    """Load and flatten the four memory-consolidate config YAMLs.

    Returns a dict shaped::

        {
            "half_lives": {episodic: 30, declarative: 90, ...},
            "link_blocklist": frozenset({"sources", ...}),
            "path_etype_rules": [(prefix, type), ...],
            "min_query_weight": 0.05,
            "max_cascade_depth": 20,
        }

    Cached at module level for the lifetime of the process (or until
    ``invalidate_memory_policy_cache()`` is called). When the loader
    or any individual config file is missing, the corresponding key
    falls back to ``_FALLBACK_*`` — the engine never crashes on a
    missing skill, it just runs in degraded mode with the same
    structural defaults the YAML would have provided.
    """
    global _memory_policy_cache
    if _memory_policy_cache is not None:
        return _memory_policy_cache

    policy: dict = {
        "half_lives": dict(_FALLBACK_HALF_LIVES),
        "link_blocklist": _FALLBACK_LINK_BLOCKLIST,
        "infra_blocklist": _FALLBACK_INFRA_BLOCKLIST,
        "path_etype_rules": list(_FALLBACK_PATH_ETYPE_RULES),
        "min_query_weight": _FALLBACK_MIN_QUERY_WEIGHT,
        "max_cascade_depth": _FALLBACK_MAX_CASCADE_DEPTH,
        "digest_source_prefixes": _FALLBACK_DIGEST_PREFIXES,
        "source_trust_confidence": dict(_FALLBACK_SOURCE_TRUST_CONFIDENCE),
    }

    loader = _memory_policy_loader
    if loader is None or not hasattr(loader, "load_skill_config_file"):
        _memory_policy_cache = policy
        return policy

    # decay.yaml — half lives
    try:
        decay = loader.load_skill_config_file("memory-consolidate", "decay.yaml")
        if isinstance(decay, dict):
            half_lives = decay.get("knowledge_type_half_lives")
            if isinstance(half_lives, dict):
                cleaned = {
                    str(k): int(v) for k, v in half_lives.items()
                    if isinstance(v, (int, float)) and v > 0
                }
                if cleaned:
                    policy["half_lives"] = cleaned
    except Exception:
        log.debug("memory.graph: decay.yaml load failed", exc_info=True)

    # inference.yaml — path → type rules + source-trust confidence map (K3)
    try:
        inf = loader.load_skill_config_file("memory-consolidate", "inference.yaml")
        if isinstance(inf, dict):
            rules = inf.get("path_to_type")
            if isinstance(rules, list):
                parsed: list[tuple[str, str]] = []
                for item in rules:
                    if isinstance(item, dict):
                        sub = item.get("substring")
                        et = item.get("entity_type")
                        if isinstance(sub, str) and isinstance(et, str):
                            parsed.append((sub, et))
                if parsed:
                    policy["path_etype_rules"] = parsed
            # K3 (2026-07-21): per-source-trust confidence multipliers.
            # Keys are frontmatter ``source_trust`` values; the special key
            # ``default_untrusted`` covers any other ``untrusted_*`` label.
            stc = inf.get("source_trust_confidence")
            if isinstance(stc, dict):
                cleaned_stc = {
                    str(k).strip().lower(): float(v)
                    for k, v in stc.items()
                    if isinstance(v, (int, float)) and 0.0 < float(v) <= 1.0
                }
                if cleaned_stc:
                    policy["source_trust_confidence"] = cleaned_stc
    except Exception:
        log.debug("memory.graph: inference.yaml load failed", exc_info=True)

    # graph-scan.yaml — link blocklist (multilingual flatten)
    try:
        scan = loader.load_skill_config_file("memory-consolidate", "graph-scan.yaml")
        if isinstance(scan, dict):
            block = scan.get("link_blocklist")
            collected: set[str] = set()
            if isinstance(block, dict):
                for _lang, items in block.items():
                    if isinstance(items, list):
                        for w in items:
                            if isinstance(w, str) and w.strip():
                                collected.add(w.strip().lower())
            elif isinstance(block, list):
                for w in block:
                    if isinstance(w, str) and w.strip():
                        collected.add(w.strip().lower())
            if collected:
                policy["link_blocklist"] = frozenset(collected)
            infra = scan.get("infrastructure_entities") if isinstance(scan, dict) else None
            infra_collected: set[str] = set()
            if isinstance(infra, dict):
                for _lang, items in infra.items():
                    if isinstance(items, list):
                        for w in items:
                            if isinstance(w, str) and w.strip():
                                infra_collected.add(w.strip().lower())
            elif isinstance(infra, list):
                for w in infra:
                    if isinstance(w, str) and w.strip():
                        infra_collected.add(w.strip().lower())
            if infra_collected:
                policy["infra_blocklist"] = frozenset(infra_collected)
            # digest_source_prefixes — temporal-aggregator path prefixes whose
            # wikilink co-occurrence is noise (2026-07-09 hairball audit). Flat
            # list of path prefixes; empty/malformed keeps the fallback.
            digests = scan.get("digest_source_prefixes")
            if isinstance(digests, list):
                dp = tuple(
                    p.strip().lower() for p in digests
                    if isinstance(p, str) and p.strip()
                )
                if dp:
                    policy["digest_source_prefixes"] = dp
    except Exception:
        log.debug("memory.graph: graph-scan.yaml load failed", exc_info=True)

    # retrieval.yaml — query weight + cascade depth
    try:
        retr = loader.load_skill_config_file("memory-consolidate", "retrieval.yaml")
        if isinstance(retr, dict):
            mqw = retr.get("min_query_weight")
            if isinstance(mqw, (int, float)) and 0.0 <= mqw <= 1.0:
                policy["min_query_weight"] = float(mqw)
            mcd = retr.get("max_cascade_depth")
            if isinstance(mcd, int) and mcd > 0:
                policy["max_cascade_depth"] = mcd
    except Exception:
        log.debug("memory.graph: retrieval.yaml load failed", exc_info=True)

    _memory_policy_cache = policy
    return policy


def _etype_from_path(relative_path: str) -> str:
    """Infer entity_type from a vault-relative path. Returns '' if no rule matches.

    Three passes:
      1. Hardcoded vault-layout rules (PROJECT.md, goals/, projects/.../tasks/).
         Structural invariants of the vault layout — cannot be overridden.
      2. Wiki subdir rules — both the new 3-level taxonomy layout
         (``wiki/entities/people/...``, ``wiki/sources/books/...``) and the
         legacy flat layout (``wiki/people/...``, ``wiki/events/...``). Both
         are kept so existing vaults and pre-taxonomy-v2 articles still
         resolve correctly during migration. Ordered most-specific first.
      3. Substring rules from the memory-consolidate inference.yaml skill
         config. User-extensible without touching code.
    """
    basename = relative_path.rsplit("/", 1)[-1]
    # Project containers
    if basename == "PROJECT.md":
        return "project"
    # Top-level goals/ directory
    if relative_path.startswith("goals/"):
        return "goal"
    # Project-scoped tasks live at projects/{slug}/tasks/*.md
    if relative_path.startswith("projects/") and "/tasks/" in relative_path:
        return "task"

    # ── Taxonomy v2 layout (3-level: wiki/<L1>/<L2>/<L3>) ──
    # Most-specific Entities subpaths first
    if "/wiki/entities/people/" in relative_path:
        return "person"
    if "/wiki/entities/organizations/" in relative_path:
        return "organization"
    if "/wiki/entities/places/" in relative_path:
        return "place"
    if "/wiki/entities/products/" in relative_path:
        return "thing"
    if "/wiki/entities/events/" in relative_path:
        return "event"
    # Digests tree → digest (L1 bucket renamed 2026-04-27 to align with
    # the entity_type rename source_summary → digest). Both wiki/digests/
    # and library/digests/ mirror the taxonomy_path prefix `digests/`.
    # Legacy `wiki/sources/` paths still resolve as digest during the
    # transition period — kept until all vaults are migrated.
    if "/wiki/digests/" in relative_path:
        return "digest"
    if "/wiki/sources/" in relative_path:  # legacy alias, pre-2026-04-27
        return "digest"
    # Knowledge tree → concept (broad — only fires when frontmatter doesn't set one)
    if "/wiki/knowledge/" in relative_path:
        return "concept"

    # ── Legacy flat layout (pre-taxonomy-v2) — kept for backward compat ──
    if "/wiki/events/" in relative_path:
        return "event"
    if "/wiki/places/" in relative_path:
        return "place"
    if "/wiki/decisions/" in relative_path:
        return "decision"
    if "/wiki/documents/" in relative_path:
        return "document"
    if "/wiki/people/" in relative_path:
        return "person"
    # /wiki/entities/* (without a typed subpath) is mixed — leave blank so
    # frontmatter wins.

    # User-extensible substring rules from inference.yaml
    for prefix, etype in _load_memory_policy()["path_etype_rules"]:
        if prefix in relative_path:
            return etype
    return ""


def _build_triple_extract_prompt() -> str:
    """Build the triple extraction prompt dynamically from the loaded ontology."""
    vocab = build_extraction_prompt()
    return f"""You are a knowledge graph extraction engine. Extract structured facts as subject-predicate-object triples from the text below.

Return a JSON array of triples. Each triple:
```json
[
  {{
    "subject": "entity name (person, company, project, concept)",
    "subject_type": "person|organization|project|concept|place|event|task|goal|decision|document",
    "predicate": "relationship verb",
    "object": "entity name or literal value",
    "object_type": "person|organization|project|concept|place|event|task|goal|decision|document|literal",
    "confidence": 0.9,
    "knowledge_type": "declarative|episodic|procedural|normative|intentional"
  }}
]
```

{vocab}

Knowledge types:
- declarative: facts ("Sarah works at Acme")
- episodic: events ("Met Sarah on April 5")
- procedural: how-to ("To deploy, run make deploy")
- normative: preferences/rules ("We prefer PostgreSQL")
- intentional: goals/plans ("Launch by Q3")

Confidence scale:
- 1.0 = explicitly stated fact
- 0.7-0.9 = strongly implied
- 0.5-0.7 = inferred from context

Rules:
- Extract ONLY facts present in the text. Never invent.
- Prefer specific predicates over generic "related_to".
- Use full entity names ("Sarah Chen" not "Sarah").
- For literal values (dates, statuses), set object_type to "literal".
- Do NOT extract internal system/pipeline terminology (status flags, transaction-type buckets, ingest/processing verbs, pipeline stage names) as entities or concepts — they are process artifacts, not facts about the user's world, even when the text discusses them.
- Maximum 30 triples per extraction.
- Return ONLY the JSON array, no other text."""


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today_iso() -> str:
    """Today's calendar date in the USER's timezone.

    Deliberately local while ``_now_iso`` above stays UTC — the split is the
    point, not an inconsistency. An instant is universal; a calendar day
    belongs to whoever is living it. These feed ``source_date`` and
    ``valid_from``, which are world-time facts a human reads back ("you
    learned this on the 15th"), and ``_world_expired`` (:4206), which gates
    whether a fact is served to chat at all — on the UTC clock a
    user-supplied ``valid_until`` expired up to a day early.
    """
    from agntspace.infra.timezone import local_today

    return local_today()


# ── Entity name quality gate ──────────────────────────────────────────
_FALLBACK_LIMITS = {  # arch:deterministic — degraded-mode defaults when junk-patterns.yaml is missing
    "max_chars": 60,
    "min_chars": 2,
    "max_words": 6,
    "reject_trailing_period": True,
}

# arch:deterministic — degraded-mode mirrors of junk-patterns.yaml value_tokens /
# currency_units / shapes (2026-07-06 epistemic audit). These keep the write-gate
# junk classifier working even when the skill YAML is missing / corrupt, so a
# fresh or damaged vault never regresses to accepting pronouns/amounts/dates as
# entities. The YAML is the real vocabulary; this is the safety net.
_FALLBACK_VALUE_TOKENS: frozenset[str] = frozenset({  # arch:deterministic — degraded-mode mirror of junk-patterns.yaml value_tokens
    # Booleans + temporal deictics ONLY. Pronouns / self-refs (i, me, you,
    # user, assistant) are DELIBERATELY excluded: they belong to owner-identity
    # resolution + ghost-collapse (ensure_user_identity), and "user" is a valid
    # canonical subject in the prediction engine. The write gate blocks only the
    # tokens that are never an entity AND never part of that resolution flow.
    "true", "false", "yesterday", "today", "tomorrow",
    "sant", "falskt", "igår", "idag", "imorgon",      # sv
    "wahr", "falsch", "gestern", "heute", "morgen",   # de
    "verdadero", "falso", "ayer", "hoy",              # es
    "vrai", "faux", "hier", "aujourd'hui",            # fr
})
_FALLBACK_CURRENCY_UNITS: frozenset[str] = frozenset({  # arch:deterministic — degraded-mode mirror of junk-patterns.yaml currency_units
    "sek", "eur", "usd", "gbp", "nok", "dkk", "chf", "pln", "czk", "jpy",
    "kr", "kronor", "krona", "öre", "ore", "cent", "cents", "dollar",
    "dollars", "euro", "euros", "pound", "pounds", "pence", "kč", "zł",
})
_FALLBACK_STATUS_TOKENS: frozenset[str] = frozenset({  # arch:deterministic — degraded-mode mirror of junk-patterns.yaml status_tokens (E5)
    # Goal/task lifecycle statuses are attribute VALUES, never entity names —
    # the live graph grew an entity named exactly "active" (2026-07-20 E5
    # measurement). As an OBJECT the fact is kept (coerced to a literal, the
    # form the deliberate `status_is` rows already use); as a NAME it is junk.
    # Whole-name match only, so "Active Directory" is untouched.
    "active", "paused", "done", "blocked", "in progress", "in-progress",
    "in_progress", "completed", "complete", "ongoing", "pending",
    "cancelled", "canceled", "on hold", "on-hold", "archived", "stalled",
    "not started",
    "aktiv", "aktivt", "pausad", "pausat", "klar", "klart", "blockerad",
    "blockerat", "pågående", "avslutad", "avslutat", "arkiverad", "väntande",  # sv
    "pausiert", "erledigt", "blockiert", "laufend", "abgeschlossen",
    "ausstehend", "archiviert",                                               # de
    "activo", "activa", "pausado", "pausada", "bloqueado", "bloqueada",
    "en curso", "completado", "completada", "pendiente", "archivado",
    "archivada", "cancelado", "cancelada",                                    # es
    "actif", "en pause", "terminé", "terminée", "bloqué", "bloquée",
    "en cours", "en attente", "archivé", "archivée", "annulé", "annulée",     # fr
})
_FALLBACK_SHAPES: dict = {  # arch:deterministic — degraded-mode mirror of junk-patterns.yaml shapes toggles
    "reject_dates": True,
    "reject_bare_numbers": True,
    "reject_amounts": True,
    "reject_paths": True,
    "reject_curly_placeholders": True,
    "reject_html_residue": True,
    "reject_embedded_amounts": True,
    "reject_payment_instruments": True,
}

# arch:deterministic — the irreducible "I don't know / nothing" placeholder set
# that MUST be blocked even when junk-patterns.yaml is missing (degraded mode).
# The YAML carries the full multilingual list; this guarantees the highest-risk
# tokens are never accepted as a name OR a literal value on a fresh/broken vault.
# Unioned into exact_names so YAML additions extend, never replace, this floor.
_FALLBACK_EXACT_NAMES: frozenset[str] = frozenset({  # arch:deterministic — irreducible placeholder floor when junk-patterns.yaml is absent
    "none", "none mentioned", "not mentioned", "not applicable", "n/a", "na",
    "no entities", "no concepts", "unknown", "undefined", "tbd", "todo",
    "placeholder", "example", "none found", "nothing", "not specified", "null",
})

# Confidence multiplier applied when an unknown predicate is normalized to
# ``related_to`` (2026-07-06 audit). A kept fallback edge is weaker evidence
# than a schema-valid one; discounting it keeps co-occurrence noise from
# outranking real facts in retrieval. arch:deterministic — a calibration
# constant, not a strategy vocabulary.
# Generous upper bound for a literal object value (2026-07-06 audit). Values
# above this are runaway prose, not data — rejected by is_junk_literal_value so
# object-to-literal coercion can't smuggle a sentence in as a "value".
_MAX_LITERAL_CHARS = 200  # arch:deterministic

# Structural junk shapes (universal technical forms, not language vocabulary —
# so these live in code with an # arch:deterministic mark, toggled per-class by
# the YAML `shapes:` block). See is_junk_entity_name.
_RE_ISO_DATE = re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$")  # arch:deterministic
_RE_DMY_DATE = re.compile(r"^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}$")  # arch:deterministic
_RE_BARE_NUMBER = re.compile(r"^[\d]+([.,\s-]\d+)*$")  # arch:deterministic — 1 / 11 / 2020 / 1-162-85
_RE_HTML_ENTITY = re.compile(r"&(#\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);", re.I)  # arch:deterministic
_RE_NONWORD = re.compile(r"[^0-9a-zà-öø-ÿ]+", re.I)  # arch:deterministic — tokenizer for amount detection
# arch:deterministic — "Full Name (ACRO)" shape for the parenthetical-acronym
# merge rule (F5). The parenthetical must be an all-caps acronym (2-16 chars,
# letters/digits/&./-) so "Apple (fruit)" and "Route 66 (scenic)" never match.
_RE_PAREN_ACRONYM = re.compile(r"^(.+?)\s*\(([A-Z][A-Z0-9&.\-]{1,15})\)\s*$")
_RE_PATH_SEGMENT = re.compile(r"^[a-z0-9._-]+$")  # arch:deterministic — a clean filesystem path segment
_RE_DECIMAL_AMOUNT = re.compile(r"\d[\d\s]*[.,]\d{2}(?!\d)")  # arch:deterministic — 1099.60 / 2 088,00 / 1 162,85
# arch:deterministic — universal payment-instrument shapes (E5). A masked PAN
# is a run of 2+ mask characters (* x •) followed by the last 2-4 digits
# ("****2453", "**** **** **** 1234", "xxxx-1234"); an IBAN is 2 letters +
# 2 check digits + 11-30 alnum, matched on the space/hyphen-squashed value.
# The mask run must border the digits, so "Exxon 123" / "Route 66" never
# match; the IBAN shape requires the WHOLE name, so no substring FPs.
_RE_MASKED_PAN = re.compile(r"[*x•]{2,}[\s\-]*\d{2,4}(?!\d)")
_RE_IBAN_SQUASHED = re.compile(r"^[a-z]{2}\d{2}[a-z0-9]{11,30}$")
_RE_SQUASH_SEPARATORS = re.compile(r"[\s\-]+")


def _is_payment_instrument_shape(lower: str) -> bool:
    """True when *lower* is a payment-instrument identifier (masked card
    number or IBAN) masquerading as an entity name — the live graph minted
    ``Mastercard ****2453`` as an entity (2026-07-20 E5 measurement). As an
    OBJECT the value is coerced to a literal (a legitimate transaction
    field); as a NAME/SUBJECT it is junk. arch:deterministic — universal
    technical shapes; the YAML `shapes:` toggle turns the class off.
    """
    if _RE_MASKED_PAN.search(lower):
        return True
    return bool(_RE_IBAN_SQUASHED.match(_RE_SQUASH_SEPARATORS.sub("", lower)))


def _is_path_shape_name(lower: str) -> bool:
    """True when *lower* looks like a filesystem path, not a slash-separated
    label. A backslash is a definitive Windows-path marker. Forward slashes
    only count when there are 2+ AND every segment is a clean path token
    (lowercase / digit / dot / hyphen / underscore, no spaces or punctuation) —
    so "system/skills/_meta/x" is a path but "Python/JS/TS", "trust / contract /
    privacy" and "and/or" are labels and are kept. arch:deterministic — a
    universal path shape, not a strategy vocabulary.
    """
    if "\\" in lower:
        return True
    if lower.count("/") >= 2:
        segs = [s for s in lower.split("/") if s]
        if segs and all(_RE_PATH_SEGMENT.match(s) for s in segs):
            return True
    return False


def _classify_value_shape(lower: str, patterns: dict, shapes: dict) -> str | None:
    """Classify *lower* as a COERCIBLE literal value shape, or None.

    Returns ``"token"`` / ``"date"`` / ``"amount"`` / ``"number"`` when the
    string is a boolean-or-deictic token, a date, a currency amount, or a bare
    number — i.e. a real VALUE that was mis-typed as an entity and should be
    routed to the literal lane rather than dropped. Returns None otherwise.

    Deliberately EXCLUDES the structural-junk classes (template placeholders,
    stringified collections, file paths, HTML residue, over-length sentences):
    those are junk as both an entity AND a literal, so they are rejected, not
    coerced. Shared by ``is_junk_entity_name`` (any hit → junk) and
    ``is_coercible_literal_shape`` (any hit → coerce). Per-class YAML toggles
    are honored so a disabled class is neither junk nor coercible.
    """
    if lower in patterns.get("value_tokens", _FALLBACK_VALUE_TOKENS):
        return "token"
    if lower in patterns.get("status_tokens", _FALLBACK_STATUS_TOKENS):
        return "status"
    if shapes.get("reject_dates", True) and (
        _RE_ISO_DATE.match(lower) or _RE_DMY_DATE.match(lower)
    ):
        return "date"
    if shapes.get("reject_amounts", True):
        toks = [t for t in _RE_NONWORD.split(lower) if t]
        if toks:
            units = patterns.get("currency_units", _FALLBACK_CURRENCY_UNITS)
            if any(t in units for t in toks) and all(
                t.isdigit() or t in units for t in toks
            ):
                return "amount"
    if shapes.get("reject_bare_numbers", True) and _RE_BARE_NUMBER.match(lower):
        return "number"
    if shapes.get("reject_payment_instruments", True) and _is_payment_instrument_shape(lower):
        return "payment"
    return None


# A hex hash / opaque ID (receipt-draft id ``a5e030855d93``, the hex tail of a
# duplicate flag ``possible_duplicate:6804222fb147``). arch:deterministic — a
# universal id shape, not a strategy vocabulary.
_RE_HEX_HASH = re.compile(r"[0-9a-f]{8,}", re.I)
# A snake_case technical flag — the finance/anomaly pipeline's own vocabulary
# stored as a literal (``implausible_past_date``, ``currency_mismatch``,
# ``future_date``, ``duplicate_suspected``). These are MACHINE-generated:
# every one is all-lowercase, all-alphabetic words joined by underscores (see
# the finance ``audit_flags`` vocabulary — none carry a digit or an uppercase
# letter). A legitimate snake_case ENTITY name is NOT machine-generated — it is
# a proper-noun / title-cased name (``Entity_B001``, ``Machine_Learning``,
# ``My_Notes``) or carries a digit token (model / product ids), so it fails the
# all-lowercase-alphabetic shape. Matched against the ORIGINAL-case value (NOT
# lowercased) so the case signal survives — the discriminator that keeps
# topic-attribution / wikilink co-occurrence edges on real snake_case names.
# The earlier ``[a-z0-9]``+lowercased-input form matched EVERY snake_case
# identifier, silently dropping legit ``(doc, mentions, my_project_notes)`` /
# ``Entity_B001`` edges on all four pure-relationship predicates for ALL
# authorities (2026-07-10 fix — was rejecting the cascade-depth test's chain).
# arch:deterministic — a universal machine-flag shape, not a strategy vocabulary.
_RE_SNAKE_FLAG = re.compile(r"^[a-z]+(?:_[a-z]+)+$")


def _is_receipt_field_literal(value: object, *, skill_loader: object | None = None) -> bool:
    """True when *value* is a TRANSACTION FIELD masquerading as an entity name:
    a currency amount, a date, a bare number/boolean/deictic, a hex draft/receipt
    id (incl. the hash tail of a ``possible_duplicate:<hash>`` flag), or a
    machine-generated snake_case pipeline/anomaly flag (``currency_mismatch``,
    ``implausible_past_date``).

    This is the discriminator for the pure-relationship gate + sweep Class N —
    it separates a receipt FIELD (junk on ``related_to``) from a legitimate
    episodic PROSE literal (``(user, said, "we should ship Friday")`` — kept)
    AND from a legitimate snake_case ENTITY name (``Entity_B001``,
    ``my_project_notes`` on a ``mentions`` edge — kept). Prose has spaces; a
    real entity name is title-cased or digit-bearing; only a machine flag is
    all-lowercase-alphabetic-underscored — see ``_RE_SNAKE_FLAG``.
    """
    if value is None:
        return False
    raw = str(value).strip()
    low = raw.lower()
    if not low:
        return False
    patterns = _load_junk_patterns(skill_loader)
    shapes = patterns.get("shapes", _FALLBACK_SHAPES)
    if _classify_value_shape(low, patterns, shapes) is not None:
        return True
    if _RE_HEX_HASH.search(low):
        return True
    # Snake-flag check runs on the ORIGINAL case (``raw``, not ``low``): the
    # all-lowercase shape IS the machine-flag discriminator, so a title-cased
    # ``Entity_B001`` / ``Machine_Learning`` entity name must not be lowercased
    # into a match.
    return bool(_RE_SNAKE_FLAG.match(raw))


def _has_embedded_amount(lower: str, patterns: dict, shapes: dict) -> bool:
    """True when *lower* is a NAME carrying an embedded decimal money amount.

    Catches a receipt line-item glued into an entity name — "PLANTAGEN 1099.60
    SEK", "kvitto ... 2 088,00 kr" — which ``reject_amounts`` misses because it
    requires the WHOLE name to be an amount (every token digit-or-currency).
    The discriminator here is a decimal amount (``\\d+[.,]\\d\\d``) sitting
    ADJACENT to a currency unit AMONG other alphabetic words.

    Deliberately conservative to avoid nuking legit names:
      - requires a two-decimal amount, so "Route 66" / "iPhone 15" / "Version
        1.5" (no ``.dd``) are safe;
      - requires a currency unit present, so "COVID-19.60", "Boeing 737.60"
        (a decimal but no currency) are safe;
      - requires ≥1 alphabetic non-currency token, so a PURE amount ("1099.60
        SEK") falls through to ``reject_amounts`` and "EUR currency" / "Svensk
        Export Kredit (SEK)" (currency word but no decimal amount) are kept.
    """
    if not shapes.get("reject_embedded_amounts", True):
        return False
    if not _RE_DECIMAL_AMOUNT.search(lower):
        return False
    units = patterns.get("currency_units", _FALLBACK_CURRENCY_UNITS)
    toks = [t for t in _RE_NONWORD.split(lower) if t]
    if not any(t in units for t in toks):
        return False
    return any(t.isalpha() and t not in units for t in toks)

# Two cache slots: one for when a skill_loader is present (real YAML),
# one for when it's absent (fallback limits).  Prevents cross-test
# contamination where a loader-equipped test poisons the cache for
# loader-less tests (or vice versa).
_junk_cache_with_loader: dict | None = None
_junk_cache_no_loader: dict | None = None


def _load_junk_patterns(skill_loader: object | None = None) -> dict:
    """Load and cache junk-patterns.yaml from kb-ingest skill config."""
    global _junk_cache_with_loader, _junk_cache_no_loader

    if skill_loader is None:
        if _junk_cache_no_loader is not None:
            return _junk_cache_no_loader
        patterns: dict = {
            "exact_names": set(_FALLBACK_EXACT_NAMES),
            "substrings": tuple(),
            "leading_tokens": tuple(),
            "limits": dict(_FALLBACK_LIMITS),
            "value_tokens": set(_FALLBACK_VALUE_TOKENS),
            "status_tokens": set(_FALLBACK_STATUS_TOKENS),
            "currency_units": set(_FALLBACK_CURRENCY_UNITS),
            "shapes": dict(_FALLBACK_SHAPES),
        }
        _junk_cache_no_loader = patterns
        return patterns

    if _junk_cache_with_loader is not None:
        return _junk_cache_with_loader

    patterns = {
        "exact_names": set(_FALLBACK_EXACT_NAMES),
        "substrings": tuple(),
        "leading_tokens": tuple(),
        "limits": dict(_FALLBACK_LIMITS),
        "value_tokens": set(_FALLBACK_VALUE_TOKENS),
        "status_tokens": set(_FALLBACK_STATUS_TOKENS),
        "currency_units": set(_FALLBACK_CURRENCY_UNITS),
        "shapes": dict(_FALLBACK_SHAPES),
        "pipeline_vocabulary": frozenset(),
        "conjunction_tokens": frozenset(),
    }

    def _flatten(section: object) -> list[str]:
        out: list[str] = []
        if isinstance(section, dict):
            for _lang, words in section.items():
                if isinstance(words, list):
                    for w in words:
                        if isinstance(w, str) and w.strip():
                            out.append(w.strip().lower())
        elif isinstance(section, list):
            for w in section:
                if isinstance(w, str) and w.strip():
                    out.append(w.strip().lower())
        return out

    try:
        raw = skill_loader.load_skill_config_file(
            "kb-ingest", "junk-patterns.yaml"
        )
    except Exception:
        log.debug("graph: junk-patterns.yaml load failed", exc_info=True)
        _junk_cache_with_loader = patterns
        return patterns

    if not isinstance(raw, dict):
        _junk_cache_with_loader = patterns
        return patterns

    # Union (not replace) with the fallback floor so the irreducible
    # placeholder set is always enforced even if a user's YAML trims it.
    patterns["exact_names"] = set(_FALLBACK_EXACT_NAMES) | set(_flatten(raw.get("exact_names")))
    patterns["substrings"] = tuple(_flatten(raw.get("substrings")))
    patterns["leading_tokens"] = tuple(_flatten(raw.get("leading_tokens")))

    yaml_limits = raw.get("limits")
    if isinstance(yaml_limits, dict):
        for key in ("max_chars", "min_chars", "max_words", "reject_trailing_period"):
            if key in yaml_limits:
                patterns["limits"][key] = yaml_limits[key]

    # value_tokens / currency_units (2026-07-06 audit) — vocabulary overrides
    # the fallback set when the YAML provides them; empty YAML section keeps
    # the fallback so a partial config never silently disables the class.
    vt = set(_flatten(raw.get("value_tokens")))
    if vt:
        patterns["value_tokens"] = vt
    st = set(_flatten(raw.get("status_tokens")))
    if st:
        patterns["status_tokens"] = st
    cu = set(_flatten(raw.get("currency_units")))
    if cu:
        patterns["currency_units"] = cu

    yaml_shapes = raw.get("shapes")
    if isinstance(yaml_shapes, dict):
        for key in _FALLBACK_SHAPES:
            if key in yaml_shapes:
                patterns["shapes"][key] = bool(yaml_shapes[key])

    # pipeline_vocabulary / conjunction_tokens (2026-07-09 finance-pipeline
    # junk audit). Both are flattened to a lowercased set (multilingual dict OR
    # flat list accepted). pipeline_vocabulary drives the authority-scoped
    # write-time block in add_triple (via is_pipeline_vocab_name) + sweep
    # Class L — it is DELIBERATELY NOT wired into is_junk_entity_name (the
    # authority-blind gate; see is_pipeline_vocab_name docstring). conjunction_
    # tokens drives sweep Class M.
    patterns["pipeline_vocabulary"] = frozenset(_flatten(raw.get("pipeline_vocabulary")))
    patterns["conjunction_tokens"] = frozenset(_flatten(raw.get("conjunction_tokens")))

    _junk_cache_with_loader = patterns
    return patterns


# File extensions that disqualify a string from being an entity name.
# A document participates in the graph as a node named by its clean title;
# the raw filename (with extension) is never the entity. Checked as a
# str.endswith() tuple in is_junk_entity_name.
# UI-chrome vocabulary for the cleanup sweep's depicts filter. Kept in sync
# with kb.service._UI_CHROME_WORDS (same audit, two call sites; a graph-local
# copy avoids a kb→memory import cycle).
_SWEEP_UI_CHROME_WORDS: frozenset[str] = frozenset({  # arch:deterministic — social/app UI button vocabulary
    "like", "repost", "send", "comment", "share", "follow", "following",
    "connect", "message", "save", "saved", "subscribe", "subscribed",
    "reply", "retweet", "tweet", "post", "posts", "login", "log", "signin",
    "signup", "sign", "menu", "home", "search", "settings", "notifications",
    "profile", "edit", "delete", "cancel", "submit", "ok", "next", "back",
    "close", "open", "view", "views", "more", "less", "show", "hide",
    "click", "tap", "button", "link", "page", "loading", "see", "all",
})

_JUNK_FILE_EXTENSIONS: tuple[str, ...] = (  # arch:deterministic — filenames are never entity names
    ".md", ".txt", ".pdf", ".pptx", ".ppt", ".docx", ".doc",
    ".csv", ".tsv", ".json", ".jsonl", ".yaml", ".yml",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp",
    ".xlsx", ".xls", ".html", ".htm", ".mp3", ".mp4", ".wav",
)


# Title prefixes the compile/digest pipeline prepends to source titles
# (e.g. "Digest: Foo" / "Source: Bar"). They belong on the wiki page header,
# not in the graph node name. Stripped by _clean_entity_display_name.
_ENTITY_NAME_PREFIXES: tuple[str, ...] = (  # arch:deterministic — pipeline title prefixes, not part of the entity name
    "digest:", "source:",
)


def _clean_entity_display_name(name: str) -> str:
    """Strip pipeline title prefixes and a trailing file extension.

    Turns ``"Digest: Förvaltarfavoritens succérecept.md"`` into
    ``"Förvaltarfavoritens succérecept"`` so a real document node carries a
    clean human name instead of a filename. Returns the input unchanged when
    it carries neither a known prefix nor a known extension. Reused by both
    the file-scan registration path and the 2026-06-03 cleanup sweep.
    """
    if not name or not isinstance(name, str):
        return name
    out = name.strip()
    # Strip a leading pipeline prefix (case-insensitive), once.
    low = out.lower()
    for pfx in _ENTITY_NAME_PREFIXES:
        if low.startswith(pfx):
            out = out[len(pfx):].strip()
            break
    # Strip a single trailing known extension (case-insensitive).
    low = out.lower()
    for ext in _JUNK_FILE_EXTENSIONS:
        if low.endswith(ext):
            out = out[: -len(ext)].strip()
            break
    return out or name.strip()


# A figure-entity slug emitted by embedded-image extraction: "<source>-page<N>-img<J>".
_FIGURE_SLUG_RE = re.compile(r"-page\d+-img\d+$")  # arch:deterministic — Phase 5 figure-entity slug shape
# A daily-memory SYNTHESIS source file (memory/YYYY/MM/memory_YYYY-MM-DD.md).
# sweep_junk Class K retracts triples whose sources are ALL of this shape — the
# output of the daily-memory self-extraction lane disabled in commit d9a37d31.
_DAILY_MEMORY_SOURCE_RE = re.compile(r"memory_\d{4}-\d{2}-\d{2}")  # arch:deterministic — daily-memory filename stem
# Slugs/names that denote a STANDALONE image source (pasted screenshot, content-hash
# library image, UUID/timestamp-named paste) vs. a real document.
_IMAGE_SOURCE_UUID_RE = re.compile(  # arch:deterministic — UUID-named image ingest
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
)
_IMAGE_SOURCE_NUMERIC_RE = re.compile(r"^\d{10,}")  # arch:deterministic — Obsidian timestamp-named pastes
_IMAGE_SOURCE_PREFIXES: tuple[str, ...] = ("img-", "pasted-image", "screenshot")  # arch:deterministic
_IMAGE_NAME_EXTENSIONS: tuple[str, ...] = (  # arch:deterministic — image file extensions only
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".bmp",
)


def _is_image_source_slug(slug: str, entities: dict) -> bool:
    """True when *slug* denotes a STANDALONE image (pasted/screenshot/hash/uuid/
    timestamp), not a real document.

    Used by the image-figure sweep (class F) so figures embedded inside real
    PDFs (the Phase 5 v2 feature, whose ``part_of`` points at a real document)
    are spared while pasted-screenshot-as-source residue is retracted.
    """
    if not slug or not isinstance(slug, str):
        return False
    low = slug.lower()
    if low.startswith(_IMAGE_SOURCE_PREFIXES) or "screenshot" in low:
        return True
    if _IMAGE_SOURCE_UUID_RE.match(low) or _IMAGE_SOURCE_NUMERIC_RE.match(low):
        return True
    nm = (entities.get(slug, {}).get("canonical_name", "") or "").lower()
    return nm.endswith(_IMAGE_NAME_EXTENSIONS)


def _significant_tokens(text: object) -> set[str]:
    """Lowercased Unicode word tokens of length >= 3 (keeps åäö/é etc.)."""
    if not text:
        return set()
    return set(re.findall(r"\w{3,}", str(text).lower(), flags=re.UNICODE))


def _related_to_evidence_unsupported(
    edge: dict, by_id: dict, entities: dict
) -> bool:
    """True iff a ``related_to`` edge is a FABRICATION: it cites evidence
    (its own + justified-by source quotes/notes) that mentions NEITHER
    endpoint by name.

    The deep dream's failure mode (2026-06-08): one episode (e.g. *"Need to
    improve my Spanish ... at the local restaurant"*) gets exploded into many
    ``related_to`` edges between proper nouns it never mentioned
    (``anders-bj-rk -> guadalajara``). This is the high-precision test that
    catches them without nuking legitimate relations:

      - **No evidence at all** -> return False (KEEP). Absence can't confirm
        fabrication; retracting on it would be guessing.
      - **Evidence mentions >= 1 endpoint** -> return False (KEEP). Pronoun-
        resolved edges land here ("I need to improve my Spanish" supports
        ``romanas -> spanish`` because "spanish" is in the quote).
      - **Evidence exists but mentions neither endpoint** -> return True
        (RETRACT). The cited source demonstrably does not support the claim.

    Endpoint names come from the registry's ``canonical_name`` (so diacritics
    survive: ``anders-bj-rk`` -> "Anders Björk" -> {anders, björk}).
    """
    evidence: set[str] = set()
    sc = edge.get("situational_context") or {}
    evidence |= _significant_tokens(sc.get("source_quote"))
    for note in edge.get("notes") or []:
        evidence |= _significant_tokens(note)
    for jid in edge.get("justified_by") or []:
        jt = by_id.get(jid)
        if not jt:
            continue
        jsc = jt.get("situational_context") or {}
        evidence |= _significant_tokens(jsc.get("source_quote"))
        for note in jt.get("notes") or []:
            evidence |= _significant_tokens(note)
    if not evidence:
        return False  # no evidence to contradict -> conservative keep

    def _endpoint_tokens(slug: str) -> set[str]:
        ent = entities.get(slug)
        name = (ent.get("canonical_name") if ent else slug) or slug
        return _significant_tokens(name) | _significant_tokens(slug.replace("-", " "))

    subj_t = _endpoint_tokens(str(edge.get("subject", "")))
    obj_t = _endpoint_tokens(str(edge.get("object", "") or ""))
    if (subj_t & evidence) or (obj_t & evidence):
        return False  # evidence supports at least one endpoint -> keep
    return True  # evidence exists, mentions neither endpoint -> fabricated


def validate_justified_by(
    refs: object, *, valid_ids: set, self_id: object = None,
) -> list[int]:
    """E6 engine gate: normalize a ``justified_by`` list to REAL triple ids.

    ``justified_by`` is the intra-graph dependency edge every downstream
    consumer does id-lookups on (retraction cascade, ``propagate_change``,
    the ``0.95^len`` inference-depth weight penalty, the health-check orphan
    sweep). Before this gate the dream writers backfilled it unvalidated:
    REM accepted any digit string the LLM echoed (dangling refs → high-
    severity ``orphaned_dependencies`` health noise) and deep extended
    without dedup (a twice-cited episode double-counted the weight penalty).

    Keeps only ints that exist in *valid_ids*, drops self-references and
    duplicates, preserves citation order. Booleans are rejected (bool is an
    int subclass — ``True`` would alias triple id 1). Never raises.
    """
    out: list[int] = []
    seen: set[int] = set()
    if not isinstance(refs, (list, tuple)):
        return out
    for x in refs:
        if isinstance(x, bool):
            continue
        if not isinstance(x, int):
            try:
                x = int(str(x).strip())
            except (TypeError, ValueError):
                continue
        if x == self_id or x in seen or x not in valid_ids:
            continue
        seen.add(x)
        out.append(x)
    return out


def is_junk_entity_name(name: str, *, skill_loader: object | None = None) -> bool:
    """Return True if *name* is structurally invalid as an entity name.

    This is the universal quality gate called from ``add_triple()`` so
    every call site is protected.  It enforces **structural** rules only:

    - Empty / None / whitespace-only
    - Bracket-wrapped placeholders ``[Your name]``
    - Exact placeholder matches from YAML (none, n/a, tbd, etc.)
    - Value shapes (dates, amounts, bare numbers, booleans/deictics)
    - Embedded money amounts ("PLANTAGEN 1099.60 SEK") — receipt line-items
    - Over 60 chars or 6+ words (sentence fragments, not names)

    It deliberately does NOT enforce the softer prose rules (leading articles,
    substring/chain-of-thought matches, comma-attribution) — those over-reject
    real proper nouns ("The New York Times", "Reason Foundation") that this
    universal gate must keep, so they stay quality-tier filters in
    ``KBService._is_junk_name()`` where ingest standards are higher.
    """
    if not name or not isinstance(name, str):
        return True
    # Decode HTML entities first (mirrors sanitize_name, 2026-07-06 audit) so a
    # legit name arriving encoded ("S&amp;P 500") is judged on its real form
    # ("S&P 500") — otherwise the residue check below would wrongly reject it.
    # Genuine leftover residue (malformed / double-encoded) still fails below.
    name = html.unescape(name)
    lower = name.strip().lower()
    if not lower:
        return True

    # Bracket-wrapped placeholders: [Your name], [TODO], [placeholder], AND
    # stringified Python collections that leak from bulk-import code paths —
    # e.g. "['BILTEMA', 'PLANTAGEN', 'BAUHAUS', 'GRANNGÅRDEN']" (2026-07-06
    # audit). Both open-and-close with a bracket; the interior is never a name.
    if lower.startswith("[") and lower.endswith("]"):
        return True

    # File names are never entity names (2026-06-03 graph audit). A real
    # document becomes a node named by its clean title, not "report.pdf" or
    # "Digest: X.md". The shared gate caps at 60 chars / 6 words, which a
    # short filename slips under — so extension-bearing names leaked in
    # (756 "Digest:…md" + 451 raw filename entities). Protects every caller
    # of this gate (add_triple + file-scan registration).
    if lower.endswith(_JUNK_FILE_EXTENSIONS):
        return True

    patterns = _load_junk_patterns(skill_loader)
    limits = patterns["limits"]
    shapes = patterns.get("shapes", _FALLBACK_SHAPES)

    # Exact matches (multilingual placeholders: none, n/a, tbd, etc.)
    if lower in patterns["exact_names"]:
        return True

    # ── Value-shaped junk (2026-07-06 epistemic audit) ────────────────────
    # Booleans/deictics, dates, bare numbers and currency amounts are attribute
    # VALUES the LLM mis-typed as entities. No proper-noun entity looks like
    # any of these. (These are the COERCIBLE shapes — as objects they route to
    # the literal lane; see is_coercible_literal_shape. As names/subjects they
    # are simply junk.) Vocab + toggles live in junk-patterns.yaml (Rule 12).
    if _classify_value_shape(lower, patterns, shapes) is not None:
        return True

    # Embedded money amount (2026-07-09 finance-pipeline audit): a merchant
    # name with a receipt total glued on — "PLANTAGEN 1099.60 SEK". A whole-
    # name amount is caught by reject_amounts above; this catches the amount
    # buried among words. Conservative (see _has_embedded_amount): needs a
    # two-decimal amount + a currency unit + an alphabetic word, so "iPhone
    # 15", "Route 66" and "Svensk Export Kredit (SEK)" are kept.
    if _has_embedded_amount(lower, patterns, shapes):
        return True

    # NB: internal pipeline vocabulary ("anomaly-flag",
    # "foreign-currency-transaction") is deliberately NOT gated here. Unlike a
    # date or an embedded amount, those are legit-SHAPED names that are only
    # junk in the finance-artifact CONTEXT — so flagging them structurally would
    # make the authority-blind orphan-sweep (Class G-orphan) retract even a
    # user-EXPLICIT entity that happens to carry the name, violating the
    # never-retract-user-explicit rail. They are handled by sweep Class L, which
    # is type- + authority-scoped. See junk-patterns.yaml pipeline_vocabulary.

    # ── Structural junk (never a valid literal either) ────────────────────
    # Unrendered template placeholders: {title}, {name}, {{var}}.
    if shapes.get("reject_curly_placeholders", True) and (
        lower.startswith("{") and lower.endswith("}")
    ):
        return True

    # Leftover HTML entity references (&nbsp; &amp; &quot; &#39;). Real names
    # are HTML-unescaped at the top of this function; residue here means a
    # malformed / double-encoded ref whose slug would fossilize "nbsp"/"amp".
    if shapes.get("reject_html_residue", True) and _RE_HTML_ENTITY.search(lower):
        return True

    # File-path-shaped names (backslash paths + clean multi-segment forward
    # paths). Slash-separated LABELS ("Python/JS/TS", "trust / contract") are
    # kept — see _is_path_shape_name.
    if shapes.get("reject_paths", True) and _is_path_shape_name(lower):
        return True

    # Length caps — prevent sentence fragments from becoming entities.
    # NB: min_chars is deliberately NOT enforced here — single-char names are
    # real entities ("C", "R", "X", "Q") and the audit's numeric junk ("1",
    # "11") is already caught by reject_bare_numbers above. Enforcing a 2-char
    # floor would false-positive on those legitimate one-letter names.
    max_chars = limits.get("max_chars", 60)
    if isinstance(max_chars, int) and max_chars > 0 and len(lower) > max_chars:
        return True

    max_words = limits.get("max_words", 6)
    if isinstance(max_words, int) and max_words > 0 and len(lower.split()) > max_words:
        return True

    return False


def is_junk_literal_value(value: object, *, skill_loader: object | None = None) -> bool:
    """Return True if *value* is unusable as a literal object value.

    The literal lane (``object_type="literal"``) legitimately stores dates,
    amounts, numbers and short free text in ``object_literal`` — so this gate
    is DELIBERATELY narrower than :func:`is_junk_entity_name`. It rejects only
    values that carry no information:

    - ``None`` / empty / whitespace-only (a fully-null literal row)
    - Exact placeholder names from YAML (``none``, ``null``, ``n/a``, ``tbd``,
      ``unknown`` …) — the LLM's way of saying "no value"
    - Stringified collections / unrendered template placeholders
      (``['a','b']``, ``{title}``)

    It does NOT reject dates/amounts/numbers/booleans — those are valid literal
    values. Added by the 2026-07-06 epistemic audit to close the literal
    trapdoor where ``object_type="literal"`` skipped every write gate.
    """
    if value is None:
        return True
    s = str(value).strip()
    if not s:
        return True
    # Runaway prose is not a useful literal value either — a generous cap keeps
    # normal values ("in progress", "25%", a short description) while blocking
    # an LLM ramble that coercion would otherwise route in as a literal.
    if len(s) > _MAX_LITERAL_CHARS:
        return True
    low = s.lower()
    patterns = _load_junk_patterns(skill_loader)
    if low in patterns["exact_names"]:
        return True
    if (low.startswith("[") and low.endswith("]")) or (
        low.startswith("{") and low.endswith("}")
    ):
        return True
    return False


def is_coercible_literal_shape(name: object, *, skill_loader: object | None = None) -> bool:
    """Return True if *name* is a value-shape that should be COERCED to a
    literal rather than dropped (2026-07-06 audit).

    A ``True`` result means: this object is junk as an ENTITY name (a date,
    amount, bare number, boolean, or deictic) but is a perfectly good LITERAL
    VALUE — so ``add_triple`` re-routes it to ``object_literal`` instead of
    minting a junk entity. Structural junk (templates, collections, paths,
    sentences) returns False and is rejected outright. This is the narrow
    counterpart to ``is_junk_entity_name``; only the coercible shape classes
    qualify.
    """
    if not name or not isinstance(name, str):
        return False
    lower = html.unescape(name).strip().lower()
    if not lower:
        return False
    patterns = _load_junk_patterns(skill_loader)
    shapes = patterns.get("shapes", _FALLBACK_SHAPES)
    return _classify_value_shape(lower, patterns, shapes) is not None


def is_hard_shape_junk_name(name: object, *, skill_loader: object | None = None) -> bool:
    """Return True for UNAMBIGUOUS structural/value junk names only.

    A deliberately NARROWER classifier than :func:`is_junk_entity_name`, for the
    cleanup sweep (Class I). It catches the shapes no legitimate entity can have
    — exact placeholders (``none``), stringified collections (``['a','b']``),
    ``{template}`` placeholders, HTML-entity residue, file paths, dates, amounts,
    bare numbers and boolean/deictic tokens — but EXCLUDES the length-based
    "sentence / long name" class. Long slugified titles are a gray zone (a real
    presentation vs. an opinion sentence) that the sweep's Class G already
    resolves via structural-edge context; retracting them by length alone would
    wrongly delete legitimate document/container nodes reached via ``part_of``.
    """
    if not name or not isinstance(name, str):
        return False
    lower = html.unescape(name).strip().lower()
    if not lower:
        return False
    patterns = _load_junk_patterns(skill_loader)
    shapes = patterns.get("shapes", _FALLBACK_SHAPES)
    if lower in patterns["exact_names"]:
        return True
    if (lower.startswith("[") and lower.endswith("]")) or (
        lower.startswith("{") and lower.endswith("}")
    ):
        return True
    if shapes.get("reject_html_residue", True) and _RE_HTML_ENTITY.search(lower):
        return True
    if shapes.get("reject_paths", True) and _is_path_shape_name(lower):
        return True
    if _has_embedded_amount(lower, patterns, shapes):
        return True
    return _classify_value_shape(lower, patterns, shapes) is not None


# ── Internal-pipeline-vocabulary gate (2026-07-09 finance-pipeline follow-up) ──
# Type + authority scope for the write-time pipeline-vocab block in
# ``add_triple``. Kept identical to sweep Class L (``_pv_types`` +
# system/inferred authority in ``sweep_junk``) so the write-time twin and the
# reversible cleanup agree on exactly which nodes count as process artifacts.
_PIPELINE_VOCAB_TYPES: frozenset[str] = frozenset(  # arch:deterministic — mirror of sweep Class L _pv_types
    {"thing", "concept", "event", "task"}
)
_PIPELINE_VOCAB_AUTHORITIES: frozenset[str] = frozenset(  # arch:deterministic — auto-extraction authorities only; explicit survives
    {"system", "inferred"}
)


def is_pipeline_vocab_name(name: object, *, skill_loader: object | None = None) -> bool:
    """Return True if *name* slugifies to a known internal-pipeline artifact.

    The finance/anomaly pipeline (and conversation/EOD extraction that
    *discusses* it) mints its own process vocabulary — status flags,
    transaction-type buckets, ingest verbs — which the extractor then emits as
    world-knowledge entities (``anomaly-flag``, ``foreign-currency-transaction``,
    ``new-receipt-ingest``). These are *context-scoped* junk: legit-SHAPED names
    that are only junk as an auto-extracted finance artifact.

    This is DELIBERATELY separate from :func:`is_junk_entity_name` (the
    structural gate the authority-blind orphan sweep keys off — see the
    2026-07-09 lessons + ``sweep_junk`` Class L). Callers MUST pair it with an
    authority + type scope (see ``add_triple`` and ``_PIPELINE_VOCAB_*``) so a
    user-EXPLICIT fact carrying the name survives — putting the check in the
    structural gate would let the orphan sweep retract that explicit fact,
    violating the never-retract-explicit rail.

    The match mirrors sweep Class L: the lowercased name OR its ``_slugify``
    form present in the ``pipeline_vocabulary`` set. Vocabulary is
    junk-patterns.yaml (Rule 12); with no skill_loader (fallback config) the
    set is empty and this is a no-op.
    """
    if not name or not isinstance(name, str):
        return False
    pipeline_vocab = _load_junk_patterns(skill_loader).get(
        "pipeline_vocabulary", frozenset()
    )
    if not pipeline_vocab:
        return False
    if name.strip().lower() in pipeline_vocab:
        return True
    slug = _slugify(name)
    return bool(slug) and slug in pipeline_vocab


# Module-level skip-pattern constants. Three sites in KnowledgeGraph
# previously declared identical local copies; consolidating prevents the
# next refactor from drifting one and not the others. The two constants
# are deliberately separate because some call sites need both, others
# only the patterns.
_GRAPH_SCAN_SKIP_PATTERNS: tuple[str, ...] = (  # arch:deterministic — KB internals + version history; never graph nodes
    "/library/",
    "/inbox/",
    "/.archives/",
    "/.history/",
    "wiki-article-templates/",  # scaffolding, not knowledge — its `title: "{title}"` frontmatter minted a "{title}" entity (2026-07-06 audit)
)
_GRAPH_SCAN_SKIP_BASENAMES: frozenset[str] = frozenset({  # arch:deterministic — structural index/identity files; never graph nodes
    "SCHEMA.md",
    "CONTRACT.md",
    "log.md",
    "_index.md",
    "_concepts.md",
})

# Foreground-first GIL yield (2026-06-06; supersedes the 2026-05-10
# fixed-cadence ``_GRAPH_SCAN_GIL_YIELD_EVERY`` mechanism). The build runs
# correctly off-loop in graph_executor, but CPU-bound Python holds the GIL —
# so the asyncio loop thread is starved for minutes on large vaults (observed:
# 255s on a 1058-file vault, then 72s on a 7,600-entity vault). Every hot build
# loop calls ``_gil_yield(counter)`` which:
#   - acts only every _GIL_YIELD_CHECK_EVERY iterations (the check is a cheap
#     float read + compare, so it's safe to call every iteration);
#   - when a user request arrived within _FOREGROUND_ACTIVE_WINDOW_SECONDS,
#     does a *real* _GIL_ACTIVE_SLEEP_SECONDS sleep — on CPython this
#     definitively hands the GIL to the loop so the queued request runs NOW
#     (bare time.sleep(0) does NOT reliably do this on Windows);
#   - when idle (or no signal wired), falls through to sleep(0) — build stays
#     fast. User clicks always win over the background build.
_GIL_YIELD_CHECK_EVERY: int = 25  # arch:deterministic — how often to consult the foreground signal
_FOREGROUND_ACTIVE_WINDOW_SECONDS: float = 2.0  # arch:deterministic — "user is interacting" window
_GIL_ACTIVE_SLEEP_SECONDS: float = 0.0005  # arch:deterministic — real sleep that hands the GIL to the loop
# Layer-4 cooperative-build hardening (2026-06-07): even when NO user request
# is in flight (a quiet compile / structural overlay with no concurrent HTTP),
# force a real GIL handoff every _GIL_IDLE_FORCE_YIELD_EVERY iterations. The
# idle fast path's bare ``sleep(0)`` does NOT reliably release the GIL on
# Windows, so a CPU-bound walk could starve the asyncio loop for SECONDS even
# with the existing yield in place (foreground-active is the only path that did
# a real sleep before). A real sub-ms sleep at this COARSE cadence bounds the
# worst-case starvation to ~N iterations of CPU work while adding only ~0.5ms
# per N — a 1700-file structural overlay pays ~9 forced sleeps ≈ 5ms total,
# negligible. MUST stay a multiple of _GIL_YIELD_CHECK_EVERY AND strictly
# greater than it, so the foreground-active fast path keeps its tighter cadence.
_GIL_IDLE_FORCE_YIELD_EVERY: int = 200  # arch:deterministic — coarse forced-yield cadence for idle CPU-bound build loops

# 2026-05-13 perf — parallel stat in _stat_filtered_files.
# Windows + antivirus per-file stat() takes 30-50ms each via path.stat(),
# making the boot-time stat sweep of ~1100 files cost 30-50 seconds
# sequentially. Each stat is a pure I/O syscall; Python releases the GIL
# during it, so a thread pool actually parallelizes the work. Empirical
# sweet spot on the user's vault: 16 workers — more threads = more
# context-switch overhead, fewer = under-saturated. The constant is
# deterministic infrastructure tuning, not strategy.
_GRAPH_STAT_WORKERS: int = 16  # arch:deterministic — Path.stat() parallelism for boot-time file-stat sweep


class KnowledgeGraph:
    """Builds and queries a knowledge graph from wiki-links and SPO triples.

    Uses:
    - EntityRegistry for all entity operations (single source of truth)
    - Ontology for predicate validation and schema enforcement
    - Two separate NetworkX graphs: wiki-links (undirected) and SPO (directed)
    """

    def __init__(
        self,
        vault: VaultReader,
        writer: VaultWriter | None = None,
        llm: LLMProvider | None = None,
        entity_registry: EntityRegistry | None = None,
        skill_loader: object | None = None,
    ) -> None:
        self._vault = vault
        self._writer = writer
        self._llm = llm
        self._agent: object | None = None  # injected post-hoc from main.py
        self._skill_loader = skill_loader
        # Foreground-first (2026-06-06): a ForegroundActivitySignal injected
        # post-hoc from main.py as ``knowledge_graph._foreground_signal = ...``.
        # When set, the CPU-bound build (_gil_yield below) does a real micro-
        # sleep — definitively handing the GIL to the event loop — the moment a
        # user request arrives, so clicks always win over the background build.
        # None until wired (tests / unwired never break — falls back to sleep(0)).
        self._foreground_signal: object | None = None
        # Phase 6D: optional embedder for rerank_by_attention and
        # resolve_by_description. Injected post-hoc from main.py
        # as ``knowledge_graph._embedder = vault_embeddings._get_model()``.
        # When set, query paths can use it automatically without every
        # caller having to pass the embedder parameter.
        self._embedder: object | None = None
        # SQL-primary storage Phase 1 slice 4b (read-flip). Injected post-hoc
        # from main.py: ``_graph_backend`` is "json" (default) or "sqlite";
        # ``_sql_reader`` is a SqliteGraphReader over graph.db. When backend is
        # "sqlite" AND the reader has rows, _load_graph_data loads entities +
        # triples FROM graph.db (the lossless ``data`` column) instead of the
        # JSON files — SQL becomes the source of truth. JSON stays as export +
        # fail-open fallback. See tasks/plan-sql-primary-storage.md.
        self._graph_backend: str = "json"
        self._sql_reader: object | None = None
        # True once _load_graph_data actually loaded from graph.db (backend
        # "sqlite" AND the db had rows). From then on the JSON files are a
        # generated EXPORT of graph.db (export_json_from_sqlite) — never
        # written from this process's memory (2026-08-23).
        self._sql_primary: bool = False
        # Memoized duplicate-entity scan (2026-07-15). find_merge_proposals is
        # an O(n²) pairwise cosine over the whole entity registry — 5–13s on a
        # hot vault — and the /graph page fires it on every visit just to put a
        # count on the Cleanup badge. Its output only moves when the registry
        # moves, so we cache one entry keyed on (registry.proposal_version,
        # scan params, dismissed set). In-memory + per-process by design: a
        # restart recomputes once, which costs exactly what today costs.
        self._merge_proposal_cache: tuple[tuple, list[dict]] | None = None
        self._merge_proposal_cache_lock = threading.Lock()
        # Wire the module-level memory policy loader so the free
        # functions (_etype_from_path, _load_memory_policy) can read
        # the memory-consolidate skill config without needing the
        # instance. Multiple KnowledgeGraph instances in one process
        # (rare but possible in tests) all share one cache; the last
        # constructor wins, which is fine because all instances in
        # the same process should be reading the same skill tree.
        if skill_loader is not None:
            _set_memory_policy_loader(skill_loader)

        # Entity registry (shared, canonical)
        if entity_registry:
            self._registry = entity_registry
        else:
            self._registry = EntityRegistry(vault=vault, writer=writer)
        # Push the infrastructure-name blocklist into the registry chokepoint
        # so the system's own container names ("KB main", "wiki", …) can never
        # be registered as knowledge entities (Rule 12: vocabulary from YAML).
        try:
            self._registry.set_infrastructure_blocklist(_load_memory_policy()["infra_blocklist"])
        except Exception:
            log.debug("infra blocklist push failed (non-fatal)", exc_info=True)

        # Inject the shared junk-name classifier into the SAME registry
        # chokepoint (2026-07-06 epistemic audit). ``add_triple`` already gates
        # its own subject/object names, but ~14 call sites write via
        # ``registry.add`` DIRECTLY (finance merchants, imports, file-scan,
        # SystemBridge) — bypassing the gate. Wiring the checker here protects
        # every writer through the one chokepoint the registry already is,
        # instead of bolting the filter onto each caller (Rule 15). The closure
        # captures this graph's skill_loader so the YAML vocab is honored.
        try:
            self._registry.set_junk_checker(
                lambda n: is_junk_entity_name(n, skill_loader=self._skill_loader)
            )
        except Exception:
            log.debug("junk checker push failed (non-fatal)", exc_info=True)

        # Owner-as-frame (set by ensure_user_identity at boot). In a personal
        # second brain the owner is the viewpoint, not a hub — almost every
        # fact relates to them by construction, so a materialized owner node
        # is tautologically central and drowns out the genuinely-central
        # entities. We keep the owner as a node ONLY for their real
        # interpersonal/structural ego-network (knows/collaborates_with/
        # reports_to/works_at/...) and route everything else (preferences,
        # interests, activity, related_to noise) away from the graph —
        # preferences already have a richer home in RELATIONSHIP.md. None
        # until the owner is known, so a vault without a filled USER.md name
        # behaves exactly as before (no gating, no pruning).
        self._owner_slug: str | None = None
        self._owner_ego_predicates: frozenset[str] = _DEFAULT_OWNER_EGO_PREDICATES

        # Wiki-link graph: undirected, co-occurrence
        self._wikilink_graph = nx.Graph()
        # SPO graph: directed, semantic relationships
        self._spo_graph = nx.DiGraph()
        # Combined view for backwards-compat queries
        self._graph = nx.Graph()

        self._node_sources: dict[str, set[str]] = {}

        # Cross-reference indexes (built during build())
        self._article_triples: dict[str, list[int]] = {}  # article path -> triple IDs
        self._article_entities: dict[str, set[str]] = {}  # article path -> entity slugs

        # Phase 4 — wiki-link snapshot persisted to memory/graph/wikilink_index.json.
        # Per-file dict: ``{relative_path: {label, entity_type, wiki_links: [raw text]}}``.
        # Stores RAW link text (the contents inside ``[[...]]``), not resolved
        # slugs, so renames + registry growth are picked up on each load.
        # Loaded by _load_graph_data, projected onto graphs by
        # _project_wikilink_index in incremental mode, mutated by
        # _scan_files_full per file. Saved by save() when dirty.
        self._wikilink_index: dict[str, dict] = {}
        self._wikilink_index_dirty: bool = False

        # Phase 6 — last-build observability snapshot. Populated by build()
        # at exit; surfaced via GET /api/graph/stats so operators can see
        # whether the most recent build was incremental or full and how
        # much work it actually did. Empty until first build() completes.
        # Shape (after build):
        #   {
        #     "mode": "incremental" | "full",
        #     "started_at": ISO-8601,
        #     "completed_at": ISO-8601,
        #     "duration_seconds": float,
        #     "files_added": int,
        #     "files_modified": int,
        #     "files_deleted": int,
        #     "files_unchanged": int,
        #     "files_processed": int,
        #     "edges_created": int,
        #     "total_indexed_files": int,
        #   }
        self._last_build_summary: dict = {}

        # SPO triples (loaded from JSON, kept in memory)
        self._triples: list[dict] = []
        self._next_triple_id: int = 1
        # Cross-process id source (2026-08-23). When installed (main.py wires
        # a SqliteTripleIdAllocator over graph.db), every new triple id comes
        # from ONE sequence shared by web/worker/scheduler, so the graph.db
        # delta sink can never REPLACE a sibling's row under a colliding id.
        # None = the process-local counter above (tests, CLI, single-process).
        self._id_allocator: object | None = None
        # security.gated_sources.GatedSourceCheck, wired in main.py.
        self._gated_source_check: object | None = None
        self._triples_dirty = False

        # Write-gate rejection tally (2026-07-06 epistemic audit). Every
        # ``add_triple`` rejection increments a reason counter instead of
        # vanishing into a DEBUG log — surfaced via ``get_stats`` so the volume
        # of blocked junk is visible (the seed for a Phase-4 review surface,
        # replacing "silent debug logs" flagged as a Rule 21 gap).
        self._rejection_stats: dict[str, int] = {}

        # ── Save coalescing (2026-06-01 perf fix) ──────────────────────────
        # Every mutation path used to call save() inline, serializing the
        # FULL entities.json (7613 entities) + triples.json (8537 triples) on
        # EVERY single add — adding one finance merchant rewrote the entire
        # graph synchronously on the event loop. On a multi-process (split)
        # deployment that CPU-heavy serialize would saturate the laptop's
        # cores and starve the sibling web process's event loop for tens of
        # seconds (the 155s block observed 2026-06-01).
        #
        # When coalescing is ENABLED (the server enables it in lifespan after
        # starting the background flusher), save() merely marks _save_pending
        # and returns immediately — the off-loop flusher writes at most once
        # per flush interval. force=True always writes inline (shutdown,
        # durability-critical points). When DISABLED (default — tests, CLI,
        # non-server contexts) save() writes inline exactly as before, so the
        # change is byte-for-byte backward-compatible off the server path.
        #
        # Durability tradeoff: a mutation persists up to one flush interval
        # later. A hard kill (-9) within that window loses the latest mutation
        # — acceptable because the graph is fully rebuildable from vault files
        # on next boot (build() reconstructs it). Graceful shutdown force-
        # flushes, so only an un-graceful kill is exposed.
        self._save_coalesce_enabled: bool = False
        self._save_pending: bool = False
        # G1a (2026-10-10): under SQL-primary, graph.db is durability. The
        # flusher used to clear `_save_pending` / `_triples_dirty` BEFORE
        # SqliteGraphSink.sync_from, so a sink failure left nothing to retry
        # until the next mutation. This flag stays set until
        # acknowledge_sqlite_persist(ok=True).
        self._sqlite_persist_pending: bool = False
        self._save_io_lock = threading.Lock()

        # Dedup index: (subject_slug, predicate, object_slug_or_literal) -> triple index
        # Turns O(n) dedup scan into O(1) lookup.
        self._dedup_index: dict[tuple, int] = {}

        # Multi-column index over the triple list. Provides O(1)
        # lookups by subject, object, layer, episode, prediction
        # outcome, and status. Rebuilt from the canonical JSON on
        # every build() call and maintained incrementally on every
        # add_triple / status mutation. Replaces the 35 O(n) linear
        # scans that would become the bottleneck at 100K+ triples.
        self._index = TripleIndex()

        # Fix #7: Extraction quality metrics — tracks LLM extraction health
        self._extraction_metrics: dict[str, Any] = {
            "total_extractions": 0,
            "total_triples_extracted": 0,
            "failed_extractions": 0,   # LLM returned invalid JSON or empty
            "empty_extractions": 0,    # LLM returned 0 triples from non-empty text
            "hallucinated_entities": 0, # Entities not found in source text
            "predicate_distribution": {},  # predicate -> count
            "knowledge_type_distribution": {},  # kt -> count
        }

        # P1.5 — read-query caches. The dashboard polls /api/graph/stats,
        # /api/graph/data, /api/graph/contradictions, /api/wiki/stale-articles
        # at intervals; each walks the full triple list + node graph on
        # every call (O(N) on a 1700-article vault). Cache each result with
        # a short TTL + explicit invalidation on every mutator. Mutations
        # win immediately via invalidate_query_caches; the TTL is the
        # safety net for any invalidation that's missed.
        #
        # Pattern: parallel instance-attribute slots per cached method
        # (cache + at-timestamp + lock); shared TTL knob (_query_cache_ttl);
        # ttl=0 disables (tests that need to observe every compute).
        # Per-cache locks so a slow get_graph_data doesn't block concurrent
        # get_stats callers.
        self._query_cache_ttl: float = 30.0  # seconds — shared across all caches
        # Stats snapshot (counts + breakdowns)
        self._stats_cache: dict | None = None
        self._stats_cache_at: float = 0.0
        self._stats_cache_lock = threading.Lock()
        # Full graph nodes+edges for UI viz
        self._graph_data_cache: dict | None = None
        self._graph_data_cache_at: float = 0.0
        self._graph_data_cache_lock = threading.Lock()
        # Contradictions list
        self._contradictions_cache: list | None = None
        self._contradictions_cache_at: float = 0.0
        self._contradictions_cache_lock = threading.Lock()
        # Stale articles list (driven by superseded/retracted backing triples)
        self._stale_articles_cache: list | None = None
        self._stale_articles_cache_at: float = 0.0
        self._stale_articles_cache_lock = threading.Lock()
        # P1.5 Phase C — arg-keyed caches. Each slot is a dict mapping a
        # hashable args tuple to (value, timestamp). The slot's lock is
        # held only during the compute-on-miss path; cache reads outside
        # the lock are race-tolerant (a concurrent invalidation may null
        # the slot mid-read, the caller falls through to recompute under
        # the lock, no correctness issue). On invalidation the whole dict
        # is replaced with a new empty one — fast + thread-safe vs. .clear()
        # mid-iteration. No size cap: invalidation on every mutation keeps
        # the dict bounded by quiet-period burst size in practice.
        self._article_triples_cache: dict[tuple, tuple[list, float]] = {}
        self._article_triples_cache_lock = threading.Lock()
        self._triple_articles_cache: dict[tuple, tuple[list, float]] = {}
        self._triple_articles_cache_lock = threading.Lock()
        self._search_entities_cache: dict[tuple, tuple[list, float]] = {}
        self._search_entities_cache_lock = threading.Lock()
        # P1.5 Phase D — audit-page reads (`/proposals` aggregator polls
        # these every 8s, the dream-review and counterfactual API routes
        # do similar). Both are side-effect-free index intersections.
        # Same arg-keyed dict pattern as Phase C; whole-dict rebind on
        # invalidation; per-cache lock so a slow rejected-hypotheses
        # walk doesn't block a concurrent dream-review caller.
        self._rejected_hypotheses_cache: dict[tuple, tuple[list, float]] = {}
        self._rejected_hypotheses_cache_lock = threading.Lock()
        self._dream_review_cache: dict[tuple, tuple[list, float]] = {}
        self._dream_review_cache_lock = threading.Lock()

    # Backwards-compat alias retained for any external caller (the test suite
    # already calls this name); routes through the unified invalidator.
    @property
    def _stats_cache_ttl(self) -> float:
        return self._query_cache_ttl

    @_stats_cache_ttl.setter
    def _stats_cache_ttl(self, value: float) -> None:
        self._query_cache_ttl = value

    def invalidate_query_caches(self) -> None:
        """Drop every cached read snapshot. Called from every mutator.

        Idempotent — safe to call on an already-empty cache. Cheap (a
        handful of attribute assignments); never raises.
        """
        self._stats_cache = None
        self._stats_cache_at = 0.0
        self._graph_data_cache = None
        self._graph_data_cache_at = 0.0
        self._contradictions_cache = None
        self._contradictions_cache_at = 0.0
        self._stale_articles_cache = None
        self._stale_articles_cache_at = 0.0
        # Phase C — arg-keyed caches. Replace with fresh dicts rather than
        # calling .clear() so any concurrent iteration over the old dict
        # by a Phase C compute-on-miss path is unaffected.
        self._article_triples_cache = {}
        self._triple_articles_cache = {}
        self._search_entities_cache = {}
        # Phase D — audit-page caches. Same whole-dict rebind pattern.
        self._rejected_hypotheses_cache = {}
        self._dream_review_cache = {}

    # Backwards-compat alias retained from Phase A. External callers + the
    # existing test suite reference this name. New code should call
    # invalidate_query_caches() directly.
    def invalidate_stats_cache(self) -> None:
        self.invalidate_query_caches()

    @property
    def registry(self) -> EntityRegistry:
        """Access the entity registry."""
        return self._registry

    # ── Backwards-compat properties ──

    @property
    def _entities(self) -> dict[str, dict]:
        """Backwards compat: delegate to registry."""
        return self._registry.entities

    @property
    def _dirty(self) -> bool:
        """Dirty if either triples or entities have unsaved changes."""
        return self._triples_dirty or self._registry.dirty

    @_dirty.setter
    def _dirty(self, value: bool) -> None:
        self._triples_dirty = value
        if not value:
            self._registry.dirty = False
        else:
            # P1.5 — every mutation flows through this setter, so invalidate
            # every cached read snapshot here in one place. Idempotent +
            # cheap (a handful of attribute nullings); locks aren't held
            # because invalidation just zeroes the slot. The next get_*
            # caller will recompute under its own lock.
            self.invalidate_query_caches()

    def _mark_persist_dirty(self) -> None:
        """Mark triples for persistence WITHOUT invalidating read caches.

        For passive bookkeeping counters (Hebbian co-recall, access counts)
        that must reach disk on the next flush but do NOT change the output
        of any cached read. ``get_graph_data`` (nodes/edges), ``get_stats``
        (counts), ``get_contradictions``, and the arg-keyed caches all derive
        from structural/epistemic fields — none reads ``co_recall_count`` or
        ``access_count``. Routing these bumps through the ``_dirty`` setter
        would call ``invalidate_query_caches()`` on every chat turn (every
        ``query_entity`` fires ``bump_co_recall``), so the viz/stats caches
        could never survive a single turn — the 30s TTL was inert under any
        active use. Setting the persistence flag directly keeps the data
        durable while leaving the read caches warm. See the A1 fix in
        tasks/plan-graph-refactor.md.
        """
        self._triples_dirty = True

    # ── File persistence ──

    def _load_graph_data(self) -> None:
        """Load entities, triples, and ontology from vault files."""
        # 2026-05-13 — surgical [build-trace] instrumentation. The prior
        # ~83s gap between build() entry and the first build-trace step
        # was untimed; we can't fix what we can't measure. Each timer is
        # try/except-safe via _log_step_timing (never raises on logger
        # failure) so a broken logger NEVER breaks the build.
        _lgd_start = time.monotonic()

        # Load ontology from skills config (or fallback to defaults)
        _t = time.monotonic()
        skills_dir = self._vault.paths.resolve("system/skills") if self._vault.paths else self._vault.vault_dir / "system" / "skills"
        load_ontology(str(skills_dir) if skills_dir.exists() else None)
        log.info("[build-trace] load_graph.ontology = %.3fs", time.monotonic() - _t)

        # SQL-primary read-flip (Phase 1 slice 4b): when graph_backend="sqlite"
        # and graph.db has rows, load entities + triples FROM SQL (lossless
        # ``data`` column) instead of the JSON files — SQL becomes the source
        # of truth. JSON stays as export + fail-open fallback: an empty db, a
        # missing reader, or any load failure drops back to the JSON path.
        use_sql = (
            self._graph_backend == "sqlite"
            and self._sql_reader is not None
            and getattr(self._sql_reader, "available", False)
        )
        sql_entities = self._sql_reader.all_entities() if use_sql else None
        if use_sql and not sql_entities:
            use_sql = False
            log.info("[build-trace] graph_backend=sqlite but graph.db empty — JSON fallback")

        _t = time.monotonic()
        if use_sql:
            _n = self._registry.load_from_records(sql_entities)
            if _n == 0:
                # load_from_records is fail-soft (returned 0 on error) — fall
                # back fully to JSON so entities + triples stay consistent.
                use_sql = False
                self._registry.load()
        else:
            self._registry.load()
        # JSON-as-export switch (2026-08-23): when graph.db is what we loaded
        # from, it is the source of truth and the JSON files are exported from
        # it after every sink sync — a single process's memory is only a slice
        # of the graph under the multiplexed deployment, and writing that slice
        # to triples.json/entities.json published a partial file that a fail-
        # open JSON boot would then load as the whole graph.
        self._sql_primary = bool(use_sql)
        self._registry.json_mirror = not self._sql_primary
        log.info(
            "[build-trace] load_graph.registry = %.3fs (entities=%d, source=%s)",
            time.monotonic() - _t,
            len(self._registry.entities) if hasattr(self._registry, "entities") else -1,
            "sqlite" if use_sql else "json",
        )

        # Phase 4: load the wiki-link snapshot. Fail-soft — if it's missing
        # / corrupt / version-mismatched, _wikilink_index stays empty and
        # the incremental branch in build() falls back to a full scan.
        _t = time.monotonic()
        self._load_wikilink_index()
        log.info(
            "[build-trace] load_graph.wikilink_index = %.3fs (entries=%d)",
            time.monotonic() - _t,
            len(self._wikilink_index),
        )

        # Load triples — from SQL (slice 4b) or JSON — then the SHARED
        # migration + dedup-index + triple-index build run identically on
        # whichever source. SQL ``data`` rows are already migrated, and the
        # migration loop is idempotent, so running it on SQL-loaded triples
        # is a safe no-op.
        _triples_source = "sqlite" if use_sql else ("json" if self._vault.exists(_TRIPLES_PATH) else None)
        if _triples_source is not None:
            try:
                _t = time.monotonic()
                if _triples_source == "sqlite":
                    self._triples = self._sql_reader.all_triples()
                    log.info(
                        "[build-trace] load_graph.triples_read(sqlite) = %.3fs (count=%d)",
                        time.monotonic() - _t,
                        len(self._triples),
                    )
                else:
                    path = self._vault.paths.resolve(_TRIPLES_PATH) if self._vault.paths else self._vault._vault_dir / _TRIPLES_PATH
                    raw = path.read_text(encoding="utf-8")
                    self._triples = json.loads(raw)
                    log.info(
                        "[build-trace] load_graph.triples_read+parse = %.3fs (count=%d, bytes=%d)",
                        time.monotonic() - _t,
                        len(self._triples),
                        len(raw),
                    )
                _t = time.monotonic()
                if self._triples:
                    self._next_triple_id = max(t.get("id", 0) for t in self._triples) + 1
                # Cross-process ids (2026-08-23): nothing below max(id)+1 may
                # be minted by THIS process or any sibling -- raise the shared
                # floor before the first new triple. Idempotent.
                if self._id_allocator is not None:
                    self._id_allocator.ensure_floor(self._next_triple_id)
                # Migrate: add fields if missing from older data. The
                # entire migration is idempotent — running it twice on the
                # same triples is a no-op. New fields default to values
                # that preserve pre-migration semantics exactly.
                for t in self._triples:
                    if "epistemic_status" not in t:
                        t["epistemic_status"] = EpistemicStatus.BELIEVED.value
                    if "knowledge_type" not in t:
                        t["knowledge_type"] = get_knowledge_type(t.get("predicate", "")).value
                    # Epistemic fix: last_verified tracks when fact was confirmed true
                    # (distinct from last_accessed which tracks when it was read)
                    if "last_verified" not in t:
                        if t.get("epistemic_status") == "verified" or t.get("authority") == "explicit":
                            t["last_verified"] = t.get("source_date") or t.get("first_seen")
                            if not t["last_verified"]:
                                log.warning("Triple #%d marked verified but has no provenance date", t.get("id", "?"))
                        else:
                            t["last_verified"] = None
                    # Invariant: verified facts must have last_verified set
                    if t.get("epistemic_status") == "verified" and not t.get("last_verified"):
                        t["last_verified"] = t.get("source_date") or t.get("first_seen") or _now_iso()
                        log.warning("Triple #%d: verified but last_verified was None, auto-set", t.get("id", "?"))
                    # Epistemic fix: justified_by tracks inference dependencies
                    if "justified_by" not in t:
                        t["justified_by"] = []
                    # ── Phase 6 (CLS) field migration ──
                    # Existing triples are all "neocortical" by definition:
                    # they were extracted from sources/conversations and
                    # written to the long-term semantic graph. Hippocampal
                    # and counterfactual layers are new with Phase 6 and
                    # only get populated by the dream phases going forward.
                    if "system_layer" not in t:
                        t["system_layer"] = "neocortical"
                    if "episode_id" not in t:
                        # Pre-Phase-6 triples have no episode_id. They're
                        # implicitly part of "the historical episode" — the
                        # dream phases will treat them as already-consolidated
                        # knowledge that doesn't need re-replay.
                        t["episode_id"] = None
                    if "situational_context" not in t:
                        # Empty dict, not None — downstream code can do
                        # ``triple["situational_context"].get("mood")`` without
                        # a None check.
                        t["situational_context"] = {}
                    if "affective_weight" not in t:
                        # Neutral. Migration is conservative — we don't
                        # retroactively assign affect to historical facts.
                        # New extractions can set this; the old ones are
                        # treated as 0.0 (no affective boost or damping).
                        t["affective_weight"] = 0.0
                    if "prediction_outcome" not in t:
                        # No prediction was tracked for pre-Phase-6 triples.
                        # The prediction loop only annotates triples it
                        # actually predicted on.
                        t["prediction_outcome"] = None
                    # ── Bayesian confidence migration (Phase 5B) ──
                    # Convert fixed confidence score to Beta(α, β) posterior.
                    # Evidence strength based on authority tier.
                    if "conf_alpha" not in t:
                        _conf = t.get("confidence", 0.8)
                        _auth = t.get("authority", "inferred")
                        _ev = {"explicit": 20.0, "system": 10.0, "inferred": 5.0}.get(_auth, 5.0)  # arch:deterministic — prior evidence per authority
                        t["conf_alpha"] = max(0.01, _conf * _ev)
                        t["conf_beta"] = max(0.01, (1.0 - _conf) * _ev)
                    if "co_recall_count" not in t:
                        # Hebbian counter starts at 0. Will be incremented
                        # by future query responses that return this
                        # triple alongside others. See Phase 6D.
                        t["co_recall_count"] = 0
                    # ── Phase 7 bi-temporal field migration (2026-04-24) ──
                    # Backfill `t_created` from the best available proxy
                    # (source_date > valid_from > first_seen) so pre-Phase-7
                    # triples have a usable system-time creation. Missing
                    # proxies remain None — system-time queries treat None
                    # t_created as "unknown, include" (permissive) so no
                    # legacy row becomes invisible.
                    if "t_created" not in t:
                        t["t_created"] = (
                            t.get("source_date")
                            or t.get("valid_from")
                            or t.get("first_seen")
                            or None
                        )
                    # t_expired: set for triples already marked superseded
                    # or retracted at migration time. Active triples remain
                    # None (still-believed by our system).
                    if "t_expired" not in t:
                        _st = t.get("status", "active")
                        _eps = t.get("epistemic_status", "")
                        if _st in ("superseded", "retracted") or _eps in ("superseded", "retracted"):
                            t["t_expired"] = (
                                t.get("superseded_at")
                                or t.get("valid_until")
                                or _now_iso()
                            )
                        else:
                            t["t_expired"] = None
                log.info("[build-trace] load_graph.migration_loop = %.3fs", time.monotonic() - _t)

                _t = time.monotonic()
                # Cross-process reconciliation (2026-08-23): with ids minted
                # from the shared sequence, two processes extracting the SAME
                # fact in the same window persist two rows (same s/p/o,
                # different ids) instead of overwriting each other. Fold them
                # here, before the indexes are built, so the graph converges
                # on every boot and the delta flush deletes the extras.
                _folded = self._fold_duplicate_active_triples()
                if _folded:
                    log.info("[build-trace] load_graph.fold_duplicates = %d row(s) folded", _folded)
                # Build dedup index from loaded triples
                self._dedup_index.clear()
                for idx, t in enumerate(self._triples):
                    if t["status"] == "active":
                        key = (t["subject"], t["predicate"], t.get("object") or t.get("object_literal"))
                        self._dedup_index[key] = idx
                log.info(
                    "[build-trace] load_graph.dedup_index = %.3fs (active=%d)",
                    time.monotonic() - _t,
                    len(self._dedup_index),
                )

                _t = time.monotonic()
                # Build the multi-column index for O(1) lookups.
                # This replaces the 35 O(n) linear scans that would
                # become the bottleneck at 100K+ triples.
                self._index.rebuild(self._triples)
                log.info("[build-trace] load_graph.triple_index_rebuild = %.3fs", time.monotonic() - _t)

                log.debug("Loaded %d triples from graph (index built)", len(self._triples))
            except Exception as e:
                log.warning("Failed to load triples (source=%s): %s", _triples_source, e)
                self._triples = []

        log.info("[build-trace] _load_graph_data TOTAL = %.3fs", time.monotonic() - _lgd_start)

    def save(self, *, force: bool = False) -> None:
        """Persist current graph state to vault JSON files.

        When save coalescing is enabled (server lifespan) and ``force`` is
        False, this records a pending-save flag and returns immediately —
        the background flusher (:meth:`flush_pending_save`) does the heavy
        serialize off the event loop, at most once per flush interval. This
        collapses a burst of N mutation saves into one off-loop write.

        ``force=True`` (and the disabled-coalescing default) write inline,
        byte-for-byte the legacy behavior — used at shutdown and any
        durability-critical point that needs the bytes on disk *now*.
        """
        if not self._writer:
            return
        if self._save_coalesce_enabled and not force:
            # Defer — the dirty flags stay set; the flusher will pick this up.
            self._save_pending = True
            return
        with self._save_io_lock:
            self._do_save_locked()
            if self._sql_primary:
                # Durability is the sink; leave retryable until it acks.
                self._sqlite_persist_pending = True
                self._save_pending = True
            else:
                self._save_pending = False

    def export_json_from_sqlite(self) -> bool:
        """Materialize entities.json + triples.json FROM graph.db (2026-08-23).

        Under ``graph_backend=sqlite`` graph.db is the source of truth and the
        JSON files are its always-fresh EXPORT (Requirement 1: markdown/JSON
        is a generated export, not the substrate). Exporting from graph.db —
        not from this process's memory — is what makes the export the UNION
        across web/worker/scheduler: each process holds only the rows it
        loaded plus its own writes, so a memory dump was a partial file, and
        a fail-open JSON boot would have loaded that slice as the whole graph.

        Called by the save flusher and by every explicit graph.db resync,
        AFTER ``SqliteGraphSink.sync_from`` so this process's latest delta is
        included. Runs on a worker thread. No-op (False) unless SQL-primary is
        active; refuses to overwrite a real export with an EMPTY read (reader
        failed / db wiped) — a missing export is recoverable, a wiped one is
        not. Returns True iff both files were written.
        """
        if not self._sql_primary or not self._writer or self._sql_reader is None:
            return False
        try:
            entities = self._sql_reader.all_entities()
            triples = self._sql_reader.all_triples()
        except Exception:
            log.exception("graph JSON export: graph.db read failed; export skipped")
            return False
        if not entities:
            log.warning(
                "graph JSON export: graph.db returned no entities — refusing to "
                "overwrite the existing export with an empty one",
            )
            return False
        entities_json = json.dumps(entities, separators=(",", ":"), ensure_ascii=False)
        triples_json = json.dumps(triples, separators=(",", ":"), ensure_ascii=False)
        with self._save_io_lock:
            # Same `graph_persist` trust label as the memory-write path — this
            # is internal bookkeeping of state the caller already decided.
            self._writer.write(_ENTITIES_PATH, entities_json, trust_reason="graph_persist")
            self._writer.write(_TRIPLES_PATH, triples_json, trust_reason="graph_persist")
        log.info(
            "Graph JSON export from graph.db: %d entities, %d triples",
            len(entities), len(triples),
        )
        return True

    def flush_pending_save(self) -> bool:
        """Write the graph iff there is pending or dirty state.

        Called by the server's background flusher via ``asyncio.to_thread``
        so the full serialize never runs on the event loop. The registry half
        serializes under its own lock; the triples half snapshots defensively
        (see :meth:`_do_save_locked`) since add_triple is lock-free. Both use
        ``trust_reason="graph_persist"`` so the VaultWriter runtime guard
        passes regardless of caller scope. Returns True if it wrote.

        Under SQL-primary (G1a), a True return means "sink should run" — pending
        flags stay set until :meth:`acknowledge_sqlite_persist` sees ``ok``.
        """
        if not self._writer:
            return False
        with self._save_io_lock:
            if not (
                self._save_pending
                or self._dirty
                or self._sqlite_persist_pending
            ):
                return False
            if self._save_pending or self._dirty:
                self._do_save_locked()
            if self._sql_primary:
                self._sqlite_persist_pending = True
                self._save_pending = True
                return True
            self._save_pending = False
            return True

    def acknowledge_sqlite_persist(self, ok: bool) -> None:
        """Clear or keep coalesced pending after a graph.db sync attempt (G1a).

        Only meaningful when ``_sql_primary`` — under the JSON backend the
        flush already persisted the substrate. ``ok=True`` clears pending so
        the next tick is quiet; ``ok=False`` leaves retryable state so the
        flusher calls the sink again without requiring a new mutation.
        """
        if not self._sql_primary:
            return
        with self._save_io_lock:
            if ok:
                self._sqlite_persist_pending = False
                self._save_pending = False
                self._triples_dirty = False
            else:
                self._sqlite_persist_pending = True
                self._save_pending = True

    def snapshot_for_sqlite(self) -> tuple[dict, list]:
        """Return defensive shallow copies of ``(entities, triples)`` for a
        graph.db re-materialization (2026-07-06 audit).

        The graph.db resync is normally coupled to the coalescing flusher, but
        durability-critical bulk mutations (``sweep_junk`` / ``unsweep_junk``)
        force-save to JSON and must resync graph.db explicitly — otherwise, with
        ``graph_backend=sqlite``, the next boot reloads the stale pre-mutation
        state from graph.db and the retractions vanish. Callers hand these to
        ``SqliteGraphSink.sync_from`` off the event loop.
        """
        return dict(self._registry._entities), list(self._triples)

    def enable_save_coalescing(self) -> None:
        """Switch save() into deferred mode. Idempotent.

        Only the server enables this — after it has started the background
        flusher that drains pending saves. Tests, CLI, and other non-server
        contexts leave it disabled so save() persists inline as before.
        """
        self._save_coalesce_enabled = True

    def _do_save_locked(self) -> None:
        """Actual persistence. Caller must hold ``self._save_io_lock``."""
        if self._sql_primary:
            # graph.db is the source of truth. The JSON files are exported
            # FROM it by export_json_from_sqlite() after the sink sync (the
            # flusher + every explicit resync call it) — writing this
            # process's memory here would publish a PARTIAL file under the
            # multiplexed deployment. Wikilink snapshot is still ours.
            # G1a: do NOT clear `_triples_dirty` here — that waits on
            # acknowledge_sqlite_persist after SqliteGraphSink.sync_from
            # returns ok. Clearing it before the sink was the silent-drop
            # bug (pending gone, graph.db stale, no retry).
            self._registry.save()  # json_mirror is off -> clears its flag only
            self._save_wikilink_index()
            return
        # Save entities via registry — the registry serializes under its own
        # lock (which add()/resolve() also respect), so it is concurrency-safe.
        self._registry.save()

        # Save triples. Since 2026-06-01 the flusher runs this on a to_thread
        # worker while another thread (chat entity extraction on the loop, KB
        # ingest in a worker) may be appending to / mutating self._triples.
        # _save_io_lock serializes flusher-vs-flusher but NOT flusher-vs-
        # mutation (add_triple is hot and deliberately lock-free), so
        # json.dumps(self._triples) can race a concurrent list append and
        # raise "list changed size during iteration". Take a shallow snapshot
        # with a small retry first — the snapshot copy is fast (pointers) and
        # serializing the stable copy can't race a list-size change. Status
        # mutations only UPDATE existing dict keys (no size change), so they
        # never raise during the snapshot serialize. Mirrors the snapshot
        # discipline EntityRegistry already uses.
        if self._triples_dirty:
            triples_snapshot: list[dict] | None = None
            for _ in range(4):
                try:
                    triples_snapshot = list(self._triples)
                    break
                except RuntimeError:
                    # Concurrent mutation changed the list mid-copy — retry.
                    continue
            if triples_snapshot is None:
                # Sustained concurrent churn — leave dirty, flusher retries
                # next tick. Never write a partial/torn snapshot.
                log.debug("Graph save: triples snapshot kept racing; deferring to next flush")
                return
            triples_json = json.dumps(triples_snapshot, separators=(",", ":"), ensure_ascii=False)
            # Internal bookkeeping write — see entity_registry.save() for
            # the rationale. Same `graph_persist` label so both halves of
            # the graph state share one audit string.
            self._writer.write(_TRIPLES_PATH, triples_json, trust_reason="graph_persist")
            self._triples_dirty = False
            log.info("Graph saved: %d entities, %d triples",
                     len(self._registry.entities), len(triples_snapshot))

        # Phase 4: persist the wiki-link snapshot if it was mutated.
        # No-op when the dirty flag is clean. Bypasses VaultWriter and
        # writes raw JSON via Path.replace() — same atomic pattern used
        # by build_index.json.
        self._save_wikilink_index()

    # ── Entity management (delegated to registry) ──

    def add_entity(
        self,
        name: str,
        entity_type: str = "concept",
        authority: str = "inferred",
        aliases: list[str] | None = None,
        decay_condition: str = "when:unaccessed:90d",
    ) -> str:
        """Add or update an entity via the registry. Returns slug."""
        return self._registry.add(
            name=name,
            entity_type=entity_type,
            authority=authority,
            aliases=aliases,
            decay_condition=decay_condition,
        )

    def _resolve_entity(self, name: str) -> str | None:
        """Resolve entity name to slug via registry."""
        return self._registry.resolve(name)

    def _entity_name(self, slug: str | None) -> str:
        """Get display name for a slug."""
        return self._registry.get_name(slug)

    @property
    def triple_count(self) -> int:
        """Number of triple rows held in memory (all statuses). Cheap; used by
        writers that must report NEW rows separately from add_triple calls that
        merged into an existing row (Rule 20: a dedup bump is not a write)."""
        return len(self._triples)

    # ── Load-time reconciliation ──

    def _fold_duplicate_active_triples(self) -> int:
        """Merge ACTIVE triples that share one dedup key into the lowest-id row.

        Two active rows with the same (subject, predicate, object) are always
        a duplicate: the dedup index can only point at one, so the other is
        invisible to dedup yet visible to every query. They arise when two
        processes of the multiplexed stack extract the same fact between
        flushes (each mints its own id from the shared sequence). Survivor =
        LOWEST id -- a process-independent rule, so siblings folding
        concurrently keep the same row and never delete each other's
        survivor. Evidence is merged, not dropped: encounter_count summed,
        source_files unioned, last_encountered/last_verified/confidence
        maxed, justified_by unioned; back-references (``justified_by``,
        ``superseded_by``) to a folded id are repointed at the survivor.
        Returns the number of rows folded away. Marks the graph dirty so the
        next flush deletes the folded rows from graph.db.
        """
        by_key: dict[tuple, list[int]] = {}
        for idx, t in enumerate(self._triples):
            if t.get("status") != "active":
                continue
            key = (t.get("subject"), t.get("predicate"), t.get("object") or t.get("object_literal"))
            by_key.setdefault(key, []).append(idx)
        dup_groups = [idxs for idxs in by_key.values() if len(idxs) > 1]
        if not dup_groups:
            return 0

        def _tid(i: int) -> int:
            v = self._triples[i].get("id")
            return int(v) if isinstance(v, int) else 1 << 62

        remap: dict[int, int] = {}
        drop: set[int] = set()
        for idxs in dup_groups:
            idxs.sort(key=_tid)
            keep = self._triples[idxs[0]]
            for i in idxs[1:]:
                other = self._triples[i]
                keep["encounter_count"] = int(keep.get("encounter_count", 0) or 0) + int(other.get("encounter_count", 0) or 0)
                for f in ("source_files", "justified_by"):
                    merged = list(keep.get(f) or [])
                    for v in other.get(f) or []:
                        if v not in merged:
                            merged.append(v)
                    keep[f] = merged
                for f in ("last_encountered", "last_verified", "last_accessed"):
                    a, b = keep.get(f), other.get(f)
                    if b and (not a or str(b) > str(a)):
                        keep[f] = b
                try:
                    keep["confidence"] = max(float(keep.get("confidence") or 0.0), float(other.get("confidence") or 0.0))
                except (TypeError, ValueError):
                    pass
                if isinstance(other.get("id"), int) and isinstance(keep.get("id"), int):
                    remap[other["id"]] = keep["id"]
                drop.add(i)
        if remap:
            for t in self._triples:
                jb = t.get("justified_by")
                if isinstance(jb, list) and any(x in remap for x in jb):
                    seen: list = []
                    for x in jb:
                        x2 = remap.get(x, x)
                        if x2 not in seen:
                            seen.append(x2)
                    t["justified_by"] = seen
                sb = t.get("superseded_by")
                if sb in remap:
                    t["superseded_by"] = remap[sb]
        self._triples = [t for i, t in enumerate(self._triples) if i not in drop]
        self._triples_dirty = True
        self._dirty = True
        return len(drop)

    # ── Triple ids ──

    def set_triple_id_allocator(self, allocator: object | None) -> None:
        """Install (or remove) the cross-process triple-id source.

        Wire BEFORE ``build()`` / ``load_projection()`` so the load can raise
        the shared floor above every persisted id; if triples are already
        loaded, the floor is raised here. ``allocator`` must expose
        ``take() -> int``, ``peek() -> int`` and ``ensure_floor(int)`` --
        ``infra.triple_ids.SqliteTripleIdAllocator`` is the production one.
        """
        self._id_allocator = allocator
        if allocator is not None and self._next_triple_id > 1:
            allocator.ensure_floor(self._next_triple_id)

    def _alloc_triple_id(self) -> int:
        """Mint the next triple id -- from the shared allocator when installed,
        else the process-local counter. The local counter is kept AHEAD of
        anything the allocator hands out so a later allocator loss can never
        re-mint below an id this process already used."""
        if self._id_allocator is not None:
            tid = int(self._id_allocator.take())
            if tid >= self._next_triple_id:
                self._next_triple_id = tid + 1
            return tid
        tid = self._next_triple_id
        self._next_triple_id += 1
        return tid

    def _peek_triple_id(self) -> int:
        """The id the next ``_alloc_triple_id`` returns (for ``superseded_by``
        back-pointers stamped before the new triple is created)."""
        if self._id_allocator is not None:
            return int(self._id_allocator.peek())
        return self._next_triple_id

    # ── Triple management ──

    def _note_rejection(self, reason: str) -> None:
        """Increment the write-gate rejection tally (2026-07-06 audit).

        Cheap, allocation-free bookkeeping so blocked junk is countable
        instead of silent. Surfaced via ``get_stats()["write_gate_rejections"]``.
        """
        self._rejection_stats[reason] = self._rejection_stats.get(reason, 0) + 1

    def _find_reject_tombstone(
        self, subj_slug: str, predicate: str, obj_key: object,
    ) -> dict | None:
        """Return an existing DELIBERATELY-REJECTED triple matching this exact
        (subject, predicate, object), or None (E7 re-learn tombstone).

        The active-only ``_dedup_index`` (built from ``status=="active"`` rows)
        MISSES a retracted tombstone (``reject_dream_belief`` sets
        ``status="retracted"``), so the caller can't find it through the fast
        path. Scan THIS subject's small fact set via the ``by_subject`` index
        (O(facts-per-subject), newest-first, same pattern as the inference
        source scan) and match on epistemic rejection. Fail-soft: no index →
        None (the guard simply doesn't fire, preserving pre-E7 behavior).
        """
        if not self._index:
            return None
        for i in reversed(self._index.by_subject.get(subj_slug, [])):
            if not (0 <= i < len(self._triples)):
                continue
            t = self._triples[i]
            if (
                t["subject"] == subj_slug
                and t["predicate"] == predicate
                and (t.get("object") or t.get("object_literal")) == obj_key
                and t.get("epistemic_status") in _REJECTION_STATUSES
            ):
                return t
        return None

    def _revive_tombstone(
        self, triple: dict, *, epistemic_status: str, source_file: str,
        confidence: float, now: str, source_gated: bool = False,
    ) -> None:
        """Revive a rejected triple IN PLACE on a user-EXPLICIT re-assertion
        (E7). The user changed their mind — the never-over-reject-explicit rail
        makes the user the authority — so un-reject rather than resurrect a
        duplicate (preserves the triple id + ``justified_by`` history).

        Flips ``status``→active + ``authority``→explicit, un-rejects epistemic
        (verified only if the incoming write is verified, else believed —
        never below), moves a counterfactual row back to the neocortex, clears
        the rejection metadata, and re-adds the row to the active
        ``_dedup_index`` (absent/removed while it was retracted).
        """
        triple["status"] = "active"
        triple["epistemic_status"] = (
            "verified" if epistemic_status == "verified" else "believed"
        )
        triple["authority"] = "explicit"
        if triple.get("system_layer") == "counterfactual":
            triple["system_layer"] = "neocortical"
        ctx = triple.get("situational_context") or {}
        if isinstance(ctx, dict):
            for _k in ("rejection_reason", "defeating_evidence_episodes",
                       "defeating_evidence_triples", "user_rejection_reason"):
                ctx.pop(_k, None)
            triple["situational_context"] = ctx
        triple["t_expired"] = None
        triple["last_verified"] = now
        triple["last_encountered"] = now
        triple["last_accessed"] = now
        triple["encounter_count"] = triple.get("encounter_count", 0) + 1
        if source_file and source_file not in triple.get("source_files", []):
            triple.setdefault("source_files", []).append(source_file)
        # Sticky gated tag (§9.12): once any contributing source was gated, the
        # fact stays gated — never cleared by a later ungated re-encounter.
        if source_gated:
            triple["source_gated"] = True
        # No agent_authored here on purpose: _revive_tombstone runs only on a
        # user-EXPLICIT re-assertion, so by definition this revival is not the
        # agent citing itself. The sticky tag set on the original triple (if
        # any) is preserved untouched.
        if confidence > triple.get("confidence", 0):
            triple["confidence"] = confidence
        # Re-index into the active dedup path (was absent while retracted).
        key = (
            triple["subject"], triple["predicate"],
            triple.get("object") or triple.get("object_literal"),
        )
        idx = self._index.id_to_idx.get(triple["id"]) if self._index else None
        if idx is not None:
            self._dedup_index[key] = idx
        self._refresh_indexed_fields(triple)
        self._dirty = True

    def set_gated_source_check(self, check: object | None) -> None:
        """Wire the question "is this source file in a gated folder?"
        (``security.gated_sources.GatedSourceCheck`` over the contract).

        Until 2026-11-10 a fact was gated only when its writer passed
        ``source_gated=True``, and only KB ingest did. The facts the system
        bridge writes from the journal, the tasks and the goals, the facts
        extracted from the agent's own reports under ``journal/agnt/`` and
        the structural project facts all carry a source file in a gated
        folder and no tag, so every reader that withholds gated facts let
        them through. The source file is on the fact; the folder list is in
        the contract; the answer is computed when the fact is read. That
        also covers facts stored before today and a folder gated tomorrow,
        with no pass over the store."""
        self._gated_source_check = check

    def gated_facts_withheld(self) -> bool:
        """Whether a reader that builds a prompt must leave gated facts
        out now: a contract is wired and its privacy mode is not local. For
        callers that hold the graph and no contract."""
        cloud = getattr(getattr(self, "_gated_source_check", None), "cloud", None)
        return bool(cloud()) if callable(cloud) else False

    def _fact_gated(self, t: dict) -> bool:
        """Whether fact ``t`` was read from a gated folder: tagged at ingest
        (``source_gated``), or any of its source files is in a gated folder
        now. Whatever the privacy mode; the caller decides whether gated
        facts are withheld (``exclude_gated``)."""
        if t.get("source_gated"):
            return True
        check = getattr(self, "_gated_source_check", None)
        if check is None:
            return False
        if getattr(check, "strict", lambda: False)() is True and not any(t.get("source_files") or ()):
            return True
        for source in t.get("source_files") or ():
            try:
                if source and check(source):
                    return True
            except Exception:  # noqa: BLE001 - an unanswerable check gates the fact
                return True
        return False

    def add_triple(
        self,
        subject: str,
        predicate: str,
        obj: str,
        authority: str = "inferred",
        source_file: str = "",
        source_date: str = "",
        source_gated: bool = False,
        agent_authored: bool = False,
        confidence: float = 0.8,
        decay_condition: str = "when:superseded",
        subject_type: str = "concept",
        object_type: str = "concept",
        epistemic_status: str = "believed",
        knowledge_type: str | None = None,
        valid_from: str | None = None,
        valid_until: str | None = None,
        # ── Phase 6 (CLS / Memory Dreaming) additions ──
        # All optional with defaults that preserve pre-Phase-6 behavior.
        # See ``Phase 6 Foundation`` block in the module docstring for the
        # full architectural rationale (Complementary Learning Systems +
        # episodic richness + affective weighting + prediction loop +
        # Hebbian co-recall).
        system_layer: str = "neocortical",
        episode_id: str | None = None,
        situational_context: dict | None = None,
        affective_weight: float = 0.0,
        prediction_outcome: str | None = None,
        reject_normalized_fallback: bool = False,
    ) -> int:
        """Add a triple with ontology validation and contradiction detection.

        Returns the triple ID. Logs warnings for schema violations but still
        stores the triple (permissive — we don't want to lose data).

        ``reject_normalized_fallback`` (2026-07-06 epistemic audit): when True,
        a triple whose predicate is UNKNOWN to the ontology (and would be
        silently normalized to ``related_to``) is rejected outright instead of
        stored as a co-occurrence edge. The dream phases pass this so their
        ``drop_related_to_fallback`` rule takes effect AFTER normalization —
        the raw-string check in the writer misses invented predicates
        (``purchase_date``, ``flagged_as``) that only become ``related_to``
        here, which was the exact bypass that flooded the graph with
        receipt-field edges.

        **Phase 6 CLS-aware fields** (all optional, all default to behavior
        equivalent to pre-Phase-6 ingest paths):

          - ``system_layer`` — ``"hippocampal"`` (episodic, fast-decay,
            high-resolution recent experience), ``"neocortical"``
            (semantic, slow-decay, statistical generalization, the default
            for backwards compatibility), or ``"counterfactual"`` (paired
            with ``epistemic_status="rejected_hypothesis"`` for the
            considered-and-rejected trail). The Phase 6 dream phases use
            this field to route between layers; existing call sites that
            don't pass it land in the neocortex, which is exactly what
            we want for non-dream extractions.

          - ``episode_id`` — opaque identifier linking all triples extracted
            from the same chat turn / journal entry / source ingest.
            Hippocampal triples MUST have an episode_id (the dream phases
            use it to walk all-facts-from-this-moment); neocortical and
            counterfactual triples may have one if they were derived from
            a single episode. Format: ``ep-<iso8601>-<short_hash>``.

          - ``situational_context`` — dict of episodic texture for
            hippocampal recall. Suggested keys: ``who_was_present``,
            ``mood``, ``surprise_level``, ``source_quote``, ``time_of_day``,
            ``surrounding_topics``. The schema is intentionally loose
            because situational context is high-dimensional and the
            extraction skill (memory-dream-light) is what shapes it.

          - ``affective_weight`` — float in [0.0, 1.0] for emotional /
            personal salience independent of epistemic confidence. Multiplies
            into effective query weight so emotionally salient facts decay
            slower and surface more readily. Default 0.0 = neutral.

          - ``prediction_outcome`` — ``"confirmed"`` if a prior prediction
            about this fact was matched by incoming evidence,
            ``"surprising"`` if it contradicted a prediction, ``None`` if
            no prediction loop ran. Used by the prediction loop to weight
            belief revision (confirmed → boost confidence; surprising →
            flag for review).
        """
        now = _now_iso()
        is_literal = object_type == "literal"

        # ── Null/empty guard (2026-06-03 graph audit) ─────────────────────
        # A triple with no subject — or an ENTITY-range edge with no object —
        # is malformed: it points at nothing and pollutes every entity query.
        # Literal-range edges legitimately carry their value in
        # ``object_literal`` with ``object=None``, so they stay exempt (the
        # ``is_literal`` branch below handles them). The audit found 582 such
        # edges (``is_a → None``, ``part_of → None``, ``related_to → None``,
        # mis-categorised ``trusts_in`` literals) had accumulated because no
        # guard rejected them at the boundary.
        if subject is None or not str(subject).strip():
            log.debug("add_triple: rejected empty subject (predicate=%s)", predicate)
            self._note_rejection("empty_subject")
            return -1
        if not is_literal and (obj is None or not str(obj).strip()):
            log.debug(
                "add_triple: rejected entity-range edge with empty object "
                "(subject=%s, predicate=%s)", subject, predicate,
            )
            self._note_rejection("empty_object")
            return -1
        # ── Literal-lane guards (2026-07-06 epistemic audit) ──────────────
        # object_type="literal" (a flag the LLM itself supplies) used to skip
        # the null guard AND the junk gate entirely, so a fully-null literal
        # ("literal" + obj=None) or a placeholder value ("none"/"null"/an empty
        # string / a stringified collection) was stored as a believed fact.
        # Close both: literals must carry a real, non-placeholder value.
        if is_literal and is_junk_literal_value(obj, skill_loader=self._skill_loader):
            log.debug(
                "add_triple: rejected junk literal value %r (subject=%s, predicate=%s)",
                obj, subject, predicate,
            )
            self._note_rejection("junk_literal")
            return -1

        # Bounds check on numeric fields
        confidence = max(0.0, min(1.0, confidence))
        affective_weight = max(0.0, min(1.0, affective_weight))

        # Resolve types via ontology
        subj_etype = resolve_entity_type(subject_type)
        obj_etype = resolve_entity_type(object_type) if not is_literal else None

        # Validate against ontology (strict mode rejects domain/range violations)
        validation = validate_triple(
            predicate, subj_etype, obj_etype, is_literal, strict=True,
        )
        if validation.errors:
            for e in validation.errors:
                log.debug("Ontology rejection: %s", e)
            self._note_rejection("ontology_error")
            return -1
        if validation.warnings:
            for w in validation.warnings:
                log.debug("Ontology warning: %s", w)
        # Use normalized predicate (maps unknown predicates to related_to)
        effective_predicate = validation.normalized_predicate or predicate

        # ── Normalized-predicate handling (2026-07-06 epistemic audit) ────
        # An UNKNOWN predicate is silently normalized to ``related_to`` — a
        # co-occurrence edge with range [any]. This normalization runs
        # DOWNSTREAM of the dream phases' raw-string ``drop_related_to`` check,
        # so invented predicates only become ``related_to`` HERE. Callers that
        # never want the fallback edge (e.g. a strict consolidation pass) can
        # opt into dropping it at the chokepoint. Off by default: episodic
        # verbs ("said", "discusses") legitimately normalize to related_to, so
        # a blanket drop would gut episodic capture — retrieval-side ranking
        # (Phase 4) is the right lever for de-emphasizing fallback edges, not a
        # write-time confidence penalty that also perturbs weight thresholds.
        if reject_normalized_fallback and (
            effective_predicate == "related_to"
            and str(predicate).strip().lower() != "related_to"
        ):
            log.debug(
                "add_triple: dropped normalized-fallback edge %r->related_to "
                "(subject=%s, obj=%s)", predicate, subject, obj,
            )
            self._note_rejection("normalized_fallback")
            return -1

        # The predicate the writer used, when the ontology could not express
        # it and the fact is stored as the catch-all. Kept on the fact, so
        # that defining the predicate later can give the fact its relation
        # back (retype_fallback_triples). Before 2026-11-10 it was dropped
        # here and only counted, which made the catch-all irreversible.
        original_predicate = (
            str(predicate).strip()
            if effective_predicate == "related_to"
            and str(predicate).strip().lower() != "related_to"
            else ""
        )

        # Determine knowledge type
        if knowledge_type:
            kt = knowledge_type
        else:
            kt = get_knowledge_type(effective_predicate).value

        # ── Junk-name gate (2026-06-08) ──────────────────────────────────
        # The shared ``is_junk_entity_name`` filter (>6 words / >60 chars /
        # bracket placeholders / file extensions) was only wired into the
        # file-scan registration path (``_register_file_as_entity``) — never
        # here, despite its own docstring claiming "called from add_triple()
        # so every call site is protected." That gap let the dream phases
        # mint opinion-SENTENCE entities such as
        # ``"VRD is not a good place to work"`` (8 words) and staple them on
        # via ``related_to`` fallbacks — the exact failure this closes. Reject
        # BEFORE ``_registry.add`` so the sentence never becomes a node.
        # Literal objects are exempt: their value lives in ``object_literal``,
        # not as an entity name. Threshold lives in the junk-patterns YAML
        # (``max_words``/``max_chars``) — tune there, not here (Rule 12).
        if is_junk_entity_name(subject, skill_loader=self._skill_loader):
            log.debug(
                "add_triple: rejected junk subject name %r (predicate=%s)",
                subject, predicate,
            )
            self._note_rejection("junk_subject")
            return -1

        # ── Receipt-field object on a PURE-RELATIONSHIP predicate (2026-07-09) ─
        # A merchant "related_to" / "mentions" / "about" a TRANSACTION FIELD
        # (amount `476.95 SEK`, date `2020-05-26`, draft-id `a5e030855d93`,
        # duplicate-flag `possible_duplicate:<hash>`) is finance-ledger data that
        # leaked into the semantic graph via the light-dream capturing receipt
        # chatter — not a relationship. These predicates (see
        # _PURE_RELATIONSHIP_PREDICATES) express only entity-to-entity links, so
        # a receipt-field object — supplied as an explicit literal OR a
        # value-shape the block below would coerce — is REJECTED here.
        # Discriminated by _is_receipt_field_literal (value-shape ∨ hex-id), NOT
        # by "is it a literal": a legitimate episodic PROSE literal
        # (`(user, said, "we should ship Friday")`, where "said"→related_to) has
        # no value-shape and survives. is_a/part_of (literal type-names) and
        # status_is/occurred_at (literal-valued range) are not in the set.
        # Runs on the NORMALIZED predicate so an invented `purchase_amount`→
        # related_to is caught. Reversible sweep Class N cleans legacy (Rule 15).
        if (
            effective_predicate in _PURE_RELATIONSHIP_PREDICATES
            and obj is not None and str(obj).strip()
            and _is_receipt_field_literal(obj, skill_loader=self._skill_loader)
        ):
            log.debug(
                "add_triple: rejected receipt-field object %r on pure-"
                "relationship predicate %s (subject=%s)", obj, effective_predicate, subject,
            )
            self._note_rejection("literal_on_relationship_predicate")
            return -1

        # ── Object junk: coerce-or-reject (2026-07-06 epistemic audit) ────
        # A value-shaped object (date, currency amount, bare number, boolean,
        # deictic) is a real VALUE the extractor mis-typed as an entity — e.g.
        # "(Project X, deadline_is, 2026-06-01)". Rather than drop the fact,
        # COERCE it to the literal lane: the value is preserved in
        # ``object_literal`` and NO junk entity/edge is minted (the audit's
        # actual complaint — dates/amounts as graph nodes). A structurally-junk
        # object (template placeholder, stringified collection, path, runaway
        # sentence, "none") is junk as BOTH an entity and a literal → reject.
        # The two gates compose: entity-junk ∧ literal-junk → reject;
        # entity-junk ∧ valid-literal → coerce. (Rule 15: re-route at the right
        # layer, don't paper over by dropping.)
        if not is_literal and is_junk_entity_name(obj, skill_loader=self._skill_loader):
            if is_coercible_literal_shape(obj, skill_loader=self._skill_loader):
                log.debug(
                    "add_triple: coerced value-shaped object %r to literal "
                    "(subject=%s, predicate=%s)", obj, subject, predicate,
                )
                self._note_rejection("coerced_object_to_literal")
                is_literal = True
                obj_etype = None
            else:
                # Structural junk (template, collection, path, sentence) — not a
                # good entity OR literal. Drop it.
                log.debug(
                    "add_triple: rejected junk object %r (subject=%s, predicate=%s)",
                    obj, subject, predicate,
                )
                self._note_rejection("junk_object")
                return -1

        # ── Internal-pipeline-vocabulary gate (2026-07-09 follow-up) ──────
        # Write-time twin of sweep Class L. The finance/anomaly pipeline — and
        # conversation/EOD extraction that DISCUSSES it — mints its own process
        # vocabulary as world-knowledge nodes: (plantagen, related_to,
        # "anomaly-flag"), (receipt, example_of, "new-receipt-ingest"). Those
        # are legit-SHAPED names that are only junk in the finance-artifact
        # CONTEXT, so they are DELIBERATELY absent from is_junk_entity_name (the
        # authority-blind orphan sweep keys off it — flagging them there would
        # retract even a user-explicit fact; see 2026-07-09 lessons). Prevent
        # NEW ones at this extraction chokepoint instead: drop an AUTO-extracted
        # (system/inferred) edge whose subject or object is a pipeline artifact
        # typed as a generic thing/concept/event/task. A user-EXPLICIT write
        # carrying the name is untouched — mirrors Class L's authority scope and
        # keeps the never-over-reject-explicit rail. The reversible sweep still
        # cleans legacy residue; this stops the source (Rule 15). Vocab is
        # junk-patterns.yaml (Rule 12); empty under the fallback config so
        # no-loader graphs no-op.
        if authority in _PIPELINE_VOCAB_AUTHORITIES:
            if getattr(subj_etype, "value", None) in _PIPELINE_VOCAB_TYPES and \
                    is_pipeline_vocab_name(subject, skill_loader=self._skill_loader):
                log.debug(
                    "add_triple: rejected pipeline-vocab subject %r "
                    "(predicate=%s, authority=%s)", subject, predicate, authority,
                )
                self._note_rejection("pipeline_vocab_subject")
                return -1
            if (
                not is_literal
                and getattr(obj_etype, "value", None) in _PIPELINE_VOCAB_TYPES
                and is_pipeline_vocab_name(obj, skill_loader=self._skill_loader)
            ):
                log.debug(
                    "add_triple: rejected pipeline-vocab object %r "
                    "(subject=%s, predicate=%s, authority=%s)",
                    obj, subject, predicate, authority,
                )
                self._note_rejection("pipeline_vocab_object")
                return -1

        # Resolve or create entities via registry
        subj_slug = self._registry.add(
            subject, entity_type=subj_etype, authority=authority,
        )

        obj_slug = None
        if not is_literal:
            obj_slug = self._registry.add(
                obj, entity_type=obj_etype or EntityType.THING, authority=authority,
            )

        # ── Self-loop detection: A related_to A is never meaningful ──
        if obj_slug and subj_slug == obj_slug:
            log.debug("add_triple: rejected self-loop %s --%s--> %s", subj_slug, effective_predicate, obj_slug)
            return -1

        # ── Owner-as-frame gate ──────────────────────────────────────────
        # In a personal second brain the owner is the viewpoint, not a hub.
        # Reject any new owner-touching triple whose predicate is NOT a
        # genuine interpersonal/structural relationship — preferences,
        # interests, activity, and the related_to fallback are frame
        # artifacts that make the owner tautologically central. No-op until
        # the owner is known (ensure_user_identity sets _owner_slug at boot),
        # so fresh vaults are unaffected.
        if self._owner_slug and (
            subj_slug == self._owner_slug or obj_slug == self._owner_slug
        ) and not self._owner_edge_kept(effective_predicate, obj_slug):
            log.debug(
                "add_triple: owner-as-frame skip %s --%s--> %s",
                subj_slug, effective_predicate, obj_slug or obj,
            )
            return -1

        # Dedup: same subject + predicate + object -> update (O(1) via index)
        dedup_key = (subj_slug, effective_predicate, obj_slug if obj_slug else obj)
        dedup_idx = self._dedup_index.get(dedup_key)
        triple = self._triples[dedup_idx] if dedup_idx is not None and dedup_idx < len(self._triples) else None

        # ── Re-learn tombstone guard (E7) ─────────────────────────────────
        # A belief the user DELIBERATELY rejected (``reject_dream_belief`` →
        # ``status``/``epistemic`` "retracted") or REM moved to the
        # counterfactual layer (``rejected_hypothesis``) must not silently come
        # back as a fresh "believed" fact when an AUTO extractor (dream /
        # ingest / chat) re-encounters the SAME (subject, predicate, object).
        # Two resurrection paths existed, both closed here:
        #   (A) a retracted tombstone sets ``status="retracted"`` → the
        #       active-only ``_dedup_index`` MISSES it → the code below minted
        #       a brand-new active/believed row.
        #   (B) a ``rejected_hypothesis`` row lives at ``status="active"`` →
        #       the active dedup HITS it → the update branch's
        #       ``_upgrade_epistemic`` ranks rejected_hypothesis as 0 and would
        #       upgrade it straight back to "believed".
        # Only a user-EXPLICIT re-assertion may revive a rejection (the
        # never-over-reject-explicit rail — the user is the authority). An AUTO
        # re-encounter is refused (-1) but COUNTED on the tombstone, so
        # repeated attempts are visible instead of silently winning. Skipped
        # when the incoming write is ITSELF a rejection (REM writing/renewing a
        # tombstone is not a resurrection).
        if epistemic_status not in _REJECTION_STATUSES:
            _tomb = None
            if triple is not None and triple.get("epistemic_status") in _REJECTION_STATUSES:
                _tomb = triple  # path (B): active rejected_hypothesis
            elif triple is None:
                _tomb = self._find_reject_tombstone(  # path (A): retracted, index-missed
                    subj_slug, effective_predicate, dedup_key[2],
                )
            if _tomb is not None:
                if authority == "explicit":
                    self._revive_tombstone(
                        _tomb, epistemic_status=epistemic_status,
                        source_file=source_file, confidence=confidence, now=now,
                        source_gated=source_gated,
                    )
                    return _tomb["id"]
                self._note_rejection("rejected_tombstone")
                _tomb["reencounter_count"] = _tomb.get("reencounter_count", 0) + 1
                _tomb["last_reencountered"] = now
                self._dirty = True
                log.debug(
                    "add_triple: refused auto-resurrection of rejected "
                    "%s --%s--> %s (epistemic=%s, authority=%s)",
                    subj_slug, effective_predicate, dedup_key[2],
                    _tomb.get("epistemic_status"), authority,
                )
                return -1

        if triple and triple["status"] == "active":
            if True:  # preserves original indentation block
                # Update existing — re-encountering a fact is a verification event
                auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
                authority_upgraded = auth_rank.get(authority, 0) > auth_rank.get(triple.get("authority", "inferred"), 0)
                if authority_upgraded:
                    triple["authority"] = authority
                # Bayesian evidence accumulation: re-encountering a fact
                # is a positive observation. Add evidence proportional to
                # the incoming confidence rather than taking max.
                _ca = triple.get("conf_alpha")
                _cb = triple.get("conf_beta")
                if _ca is not None and _cb is not None:
                    # Existing Bayesian triple — add evidence
                    _ca += confidence * 1.0       # weighted positive observation
                    _cb += (1.0 - confidence) * 1.0
                    triple["conf_alpha"] = _ca
                    triple["conf_beta"] = _cb
                    triple["confidence"] = _ca / (_ca + _cb) if (_ca + _cb) > 0 else confidence
                elif confidence > triple.get("confidence", 0):
                    # Legacy triple without Bayesian fields — old behavior
                    triple["confidence"] = confidence
                # Track re-encounters separately from query access.
                # Dedup should NOT bump last_accessed — that defeats unaccessed decay.
                # A fact re-mentioned in passing is not the same as a fact actively queried.
                # last_accessed is only set by query_entity() and similar read paths.
                triple["last_encountered"] = now
                triple["encounter_count"] = triple.get("encounter_count", 0) + 1
                if original_predicate and not triple.get("original_predicate"):
                    triple["original_predicate"] = original_predicate
                # Check for new independent source BEFORE appending
                new_source = bool(source_file and source_file not in triple.get("source_files", []))
                if new_source:
                    triple.setdefault("source_files", []).append(source_file)
                # Sticky gated tag (§9.12): once gated, stays gated.
                if source_gated:
                    triple["source_gated"] = True
                if agent_authored:
                    triple["agent_authored"] = True
                # Re-encountering a fact is corroboration evidence.
                # Set last_verified when: authority upgrade, explicit/verified,
                # OR a new independent source confirms it.
                if authority_upgraded or authority == "explicit" or epistemic_status == "verified" or new_source:
                    triple["last_verified"] = now
                # Upgrade epistemic status
                self._upgrade_epistemic(triple, epistemic_status)
                # P2.6: refresh set-based indexes (authority and/or epistemic_status
                # may have changed in this dedup branch).
                self._refresh_indexed_fields(triple)
                self._dirty = True
                return triple["id"]

        # Contradiction detection for single-cardinality predicates
        contradiction = self._detect_contradiction(
            subj_slug, effective_predicate, obj_slug, obj if is_literal else None,
            authority, confidence,
            new_valid_from=valid_from,
        )

        # Handle contradiction result
        _reverse_supersede = contradiction.get("_reverse_supersede") if contradiction else False
        _temporal_succession = contradiction.get("_temporal_succession") if contradiction else False

        # Cascade: if a triple was superseded, propagate to related triples.
        # Skip for temporal successions — those are clean transitions, not errors.
        if contradiction and not _reverse_supersede and not _temporal_succession:
            cascade_result = self.propagate_change(contradiction["id"])
            if cascade_result.get("cascaded", 0):
                log.info(
                    "Contradiction cascade: %d triples affected by supersession of #%d",
                    cascade_result["cascaded"], contradiction["id"],
                )

        # New triple
        triple_id = self._alloc_triple_id()

        # Bayesian confidence: convert point estimate to Beta posterior.
        # Authority determines the prior strength: explicit facts start
        # with more evidence (tighter posterior) than inferred ones.
        _prior_evidence = {"explicit": 20.0, "system": 10.0, "inferred": 5.0}  # arch:deterministic — prior evidence weights per authority tier
        _ev = _prior_evidence.get(authority, 5.0)
        _ca = max(0.01, confidence * _ev)
        _cb = max(0.01, (1.0 - confidence) * _ev)

        # Capture the enclosing correlation_id (if any) so user approval
        # of triple-derived content (dream-review confirm/reject) can feed
        # back into the evolution layer's per-run feedback signal.
        # Empty string when no scope is active — graceful no-op for direct
        # graph writes from non-agent code paths.
        try:
            from agntspace.activity.decisions import current_correlation_id as _cid
            _triple_corr_id = _cid() or ""
        except Exception:
            _triple_corr_id = ""

        triple: dict[str, Any] = {
            "id": triple_id,
            "subject": subj_slug,
            "predicate": effective_predicate,
            "authority": authority,
            "confidence": confidence,
            "conf_alpha": _ca,
            "conf_beta": _cb,
            "epistemic_status": epistemic_status,
            "knowledge_type": kt,
            "source_files": [source_file] if source_file else [],
            "source_date": source_date or _today_iso(),
            # Privacy (§9.12): the source file was under a gated directory. A
            # sticky, mode-INDEPENDENT tag set at capture time (ingest may run
            # in local mode); the query-time gate drops such facts from cloud-
            # LLM context. Never un-set on re-encounter — once gated, gated.
            "source_gated": bool(source_gated),
            # Provenance (epistemic RC3): this fact came from prose the AGENT
            # wrote (EOD reports, briefings, reflections) rather than from the
            # user or an external source. Sticky and mode-independent, exactly
            # like source_gated above.
            #
            # It deliberately does NOT reduce the fact's authority — EOD
            # reports summarize real activity-log events, so the facts are
            # often genuine. What it prevents is the COMPOUNDING read-back
            # loop: agent-authored facts are withheld from the auto-injected
            # "# Relevant Memories" block, so the agent's own narrative cannot
            # quietly become tomorrow's evidence for itself. They remain fully
            # queryable on demand.
            "agent_authored": bool(agent_authored),
            "decay_condition": decay_condition,
            "last_accessed": now,
            "last_verified": now if epistemic_status == "verified" or authority in ("explicit", "system") else None,
            "justified_by": [],
            "access_count": 0,
            "status": "active",
            "valid_from": valid_from or source_date or _today_iso(),
            "valid_until": valid_until,
            # ── Phase 7 bi-temporal fields (Graphiti-inspired, 2026-04-24) ──
            # World time vs system time: `valid_from`/`valid_until` describe
            # when the fact is true in REALITY. `t_created`/`t_expired`
            # describe when WE learned/invalidated the row. They're
            # orthogonal — a fact can be world-valid but system-expired
            # (we retracted our belief in it) or world-expired but
            # system-current (we still believe a stale fact). Point-in-time
            # queries over system time answer "what did I BELIEVE on date X"
            # instead of "what was actually TRUE on date X".
            "t_created": now,
            "t_expired": None,
            # ── Phase 6 CLS fields ──
            "system_layer": system_layer,
            "episode_id": episode_id,
            "situational_context": situational_context or {},
            "affective_weight": float(affective_weight) if affective_weight else 0.0,
            "prediction_outcome": prediction_outcome,
            # Hebbian co-recall counter — incremented when this triple is
            # returned alongside other triples in the same query response.
            # See Phase 6D ``bump_co_recall`` for the increment path.
            "co_recall_count": 0,
            # Evolution attribution (Phase 5+ feedback loop):
            # the correlation_id of the scope that produced this triple
            # so dream-review confirm/reject can find the dream-phase run
            # and apply feedback to its outcome.
            "correlation_id": _triple_corr_id,
        }
        if original_predicate:
            triple["original_predicate"] = original_predicate
        if is_literal:
            triple["object_literal"] = obj
            triple["object"] = None
        else:
            triple["object"] = obj_slug
            triple["object_literal"] = None

        if contradiction and not _reverse_supersede:
            triple["supersedes"] = contradiction["id"]
        elif _reverse_supersede:
            # New triple is less credible — mark it as superseded by the existing one
            triple["status"] = "superseded"
            triple["superseded_by"] = contradiction["id"]
            triple["epistemic_status"] = EpistemicStatus.SUPERSEDED.value
            triple["valid_until"] = now
            # System time: we BORN this row already knowing it was superseded,
            # so t_expired == t_created. Downstream system-time queries treat
            # [t_created, t_expired) as the "believed" window.
            triple["t_expired"] = now

        self._triples.append(triple)
        new_idx = len(self._triples) - 1
        self._dedup_index[dedup_key] = new_idx
        self._index.on_add(new_idx, triple)
        self._dirty = True
        # Reweight-on-write (2026-07-06 audit Phase 4): compute effective_weight
        # immediately so it is never None. A None weight auto-passed the query
        # serve gate but was excluded from the review queue (served-but-
        # unreviewable, Rule 21 inversion) until the weekly reflection's batch
        # reweight() happened to run — up to 7 days later.
        self._reweight_triple(triple)

        # Add edge to SPO graph
        if obj_slug:
            subj_name = self._registry.get_name(subj_slug)
            obj_name = self._registry.get_name(obj_slug)
            weight = AUTHORITY_WEIGHTS.get(authority, 1.0) * confidence
            if self._spo_graph.has_edge(subj_name, obj_name):
                existing = self._spo_graph[subj_name][obj_name]
                existing["weight"] = existing.get("weight", 1.0) + weight
                relations = existing.get("relations", [])
                if effective_predicate not in relations:
                    relations.append(effective_predicate)
                    existing["relations"] = relations
            else:
                self._spo_graph.add_edge(
                    subj_name, obj_name,
                    relation=effective_predicate, relations=[effective_predicate],
                    weight=weight, source="spo",
                )
            # Also add to combined graph for backwards compat
            if not self._graph.has_edge(subj_name, obj_name):
                self._graph.add_edge(
                    subj_name, obj_name,
                    relation=effective_predicate, relations=[effective_predicate],
                    weight=weight, source="spo",
                )
            else:
                existing = self._graph[subj_name][obj_name]
                existing["weight"] = existing.get("weight", 1.0) + weight
                relations = existing.get("relations", [])
                if effective_predicate not in relations:
                    relations.append(effective_predicate)
                    existing["relations"] = relations

        # Run inference rules (e.g., collaborates_with → knows)
        if not is_literal and obj_slug:
            self._run_inference(
                subject=subject, predicate=effective_predicate, obj=obj,
                subj_slug=subj_slug, obj_slug=obj_slug,
                subject_type=subject_type, object_type=object_type,
                source_file=source_file, source_date=source_date,
            )

        # Record as a verifiable mutation in the current skill scope (if any)
        try:
            from agntspace.activity.decisions import note_graph_triple
            note_graph_triple(1)
        except Exception:
            pass

        return triple_id

    # ── Phase 6 CLS layer helpers ──

    def triples_by_layer(self, layer: str, *, active_only: bool = True) -> list[dict]:
        """Return all triples in a given system layer.

        Layer is one of ``"hippocampal"``, ``"neocortical"``, or
        ``"counterfactual"``. The dream phases use this to walk
        their input set: light dream reads recent hippocampal episodes,
        deep dream reads hippocampal + writes neocortical, REM dream
        reads neocortical + writes counterfactual rejections.

        Pre-Phase-6 triples that lack a ``system_layer`` field are
        treated as ``neocortical`` (this matches the migration default
        in ``_load_graph_data``). Querying for ``"neocortical"`` returns
        them naturally; querying for ``"hippocampal"`` does not.

        ``active_only`` filters out triples whose ``status`` is anything
        other than ``"active"`` (deleted, retired, etc.) — the default
        is what almost every caller wants.

        Uses the TripleIndex for O(1) lookup when available, falls
        back to linear scan for robustness.
        """
        if active_only:
            indices = self._index.active_in_layer(layer)
            if indices or self._index.active_set:
                return [self._triples[i] for i in indices if i < len(self._triples)]
        # Fallback: linear scan (index not yet built, or active_only=False)
        out: list[dict] = []
        for t in self._triples:
            if active_only and t.get("status") != "active":
                continue
            if t.get("system_layer", "neocortical") == layer:
                out.append(t)
        return out

    def triples_by_episode(self, episode_id: str) -> list[dict]:
        """Return every triple tagged with a given episode_id.

        Used by the dream phases to walk "all facts extracted from this
        moment" — e.g. when consolidating a hippocampal episode into
        neocortical patterns, the deep-dream handler reads the full set
        of episodic triples and looks for statistical structure across
        them. Also used by the episodic recall path: "what was I doing
        the last time I saw Sarah" → look up an episode_id from a hint,
        then return its full situational context.

        Returns triples in insertion order (which is also chronological
        within an episode because triple_id is monotonic).

        Uses the TripleIndex for O(1) lookup when available.
        """
        if not episode_id:
            return []
        indices = self._index.with_episode(episode_id)
        if indices:
            return [self._triples[i] for i in indices if i < len(self._triples)]
        # Fallback: linear scan
        return [t for t in self._triples if t.get("episode_id") == episode_id]

    def bump_co_recall(self, triple_ids: list[int]) -> None:
        """Hebbian co-recall increment.

        When the agent returns multiple triples in the same query
        response, the *fact that they were retrieved together* is
        information. Real neural systems strengthen connections
        between co-active units; we strengthen the per-triple
        ``co_recall_count`` so triples that frequently appear together
        in answers gradually become more retrievable as a cluster.

        Call this from the query path AFTER the response is assembled
        with the list of triple IDs that ended up in the response.
        Calling with an empty or single-element list is a no-op
        (co-recall is meaningful only across pairs).

        Wired into ``query_entity`` as of Phase 6D — every multi-triple
        query response automatically increments the counter on the
        triples it returns. Future query paths that compose triples
        across calls (e.g. multi-hop traversal) should also call this
        with the full set of contributing triple IDs.
        """
        if not triple_ids or len(triple_ids) < 2:
            return
        triple_set = set(triple_ids)
        unresolved = set(triple_set)

        # The query path already has stable triple IDs, and TripleIndex keeps
        # their current list slots.  Resolve through that index instead of
        # scanning the entire vault for every entity query.  Besides making
        # co-recall O(returned triples) rather than O(all triples), validating
        # the ID at the resolved slot prevents a stale/corrupt index from
        # mutating the wrong fact.  The narrow fallback preserves the previous
        # behaviour for graphs loaded without a usable index.
        if self._index is not None:
            for tid in triple_set:
                idx = self._index.id_to_idx.get(tid)
                if idx is None or not 0 <= idx < len(self._triples):
                    continue
                triple = self._triples[idx]
                if triple.get("id") != tid:
                    continue
                triple["co_recall_count"] = int(triple.get("co_recall_count", 0)) + 1
                unresolved.discard(tid)

        if unresolved:
            for triple in self._triples:
                tid = triple.get("id")
                if tid not in unresolved:
                    continue
                triple["co_recall_count"] = int(triple.get("co_recall_count", 0)) + 1
                unresolved.discard(tid)
                if not unresolved:
                    break
        # Persist the bumped counters on the next flush, but do NOT invalidate
        # read caches — co_recall_count feeds no cached read. Routing this
        # through `self._dirty = True` made every chat turn wipe the viz/stats
        # cache (query_entity → bump_co_recall on every turn). A1 fix.
        self._mark_persist_dirty()

    # ── Phase 6D: Attention re-ranking + description-as-address ──

    def get_embedder(self) -> object | None:
        """Return the embedding model for neural-enhanced queries.

        Resolution order:
          1. ``self._embedder`` — explicitly set (tests, manual override)
          2. ``self._embeddings_service._get_model()`` — the real BGE-M3
             from VaultEmbeddings, lazy-loaded on first call
          3. ``None`` — no embedder available, methods fall back gracefully
        """
        if self._embedder is not None:
            return self._embedder
        svc = getattr(self, "_embeddings_service", None)
        if svc is not None and hasattr(svc, "_get_model"):
            try:
                return svc._get_model()
            except Exception:
                log.debug("get_embedder: _get_model() failed", exc_info=True)
        return None

    def _triple_text(self, triple: dict) -> str:
        """Render a triple as natural-language text for embedding.

        The output is just enough English to embed meaningfully — subject,
        predicate, object — without leaking metadata. Used by both the
        attention re-ranker and any future text-based triple search.
        """
        subj = self._registry.get_name(triple.get("subject", ""))
        pred = (triple.get("predicate") or "").replace("_", " ")
        obj_slug = triple.get("object")
        obj = self._registry.get_name(obj_slug) if obj_slug else (triple.get("object_literal") or "")
        return f"{subj} {pred} {obj}".strip()

    def rerank_by_attention(
        self,
        triples: list[dict],
        context_text: str,
        embedder: object | None,
        *,
        top_k: int | None = None,
    ) -> list[dict]:
        """Re-rank triples by embedding similarity to a context string.

        Modern attention mechanisms ask "given this query, which inputs
        matter?". We do the same here at query time: embed the conversation
        context once, embed each candidate triple's textualization, score by
        cosine similarity, and return the list re-ordered by score (with
        the original ranking preserved as a stable secondary sort).

        Each result triple gets two extra fields injected for caller
        introspection:
          - ``attention_score`` — float in [-1, 1] (typically 0..1 for text)
          - ``attention_rank`` — 1-based position after re-ranking

        ``embedder`` must expose ``embed(texts: list[str]) -> list[vector]``.
        Pass the Ollama-backed ``OllamaEmbedModel`` (or any object with
        the same shape — fastembed-compatible stubs work for tests). If
        ``embedder`` is None, this is a no-op: the original list is
        returned unchanged. Same for empty inputs.

        ``top_k``, if set, truncates the re-ranked output. Useful for
        keeping the agent's context window small.

        This method is pure (no graph mutation, no LLM call) and synchronous
        — it can be called from any code path including the chat hot loop.

        Internally this is a thin wrapper over :meth:`rerank_texts_by_attention`
        (the general engine): it textualizes each triple via ``_triple_text``
        under a temporary key, delegates, then strips that key so callers get
        clean triples. The early-return guards are kept here so the no-op
        paths return the *original* objects (value-identical) rather than
        copies — the existing tests assert ``result == triples`` on those
        paths.
        """
        if not triples or embedder is None:
            return triples[:top_k] if top_k else triples
        if not context_text or not isinstance(context_text, str):
            return triples[:top_k] if top_k else triples

        prepared = [{**t, "_rerank_text": self._triple_text(t)} for t in triples]
        out = self.rerank_texts_by_attention(
            prepared, context_text, embedder, text_key="_rerank_text", top_k=top_k,
        )
        for item in out:
            if isinstance(item, dict):
                item.pop("_rerank_text", None)
        return out

    def rerank_texts_by_attention(
        self,
        items: list[dict],
        context_text: str,
        embedder: object | None,
        *,
        text_key: str,
        top_k: int | None = None,
    ) -> list[dict]:
        """Re-rank ANY list of dicts by embedding similarity to a query.

        This is the general engine behind :meth:`rerank_by_attention`,
        generalized so heterogeneous retrieval candidates — graph facts,
        vault FTS5 hits, semantic chunks, daily-memory excerpts — can all be
        ranked against ONE query on the same axis. Each item is textualized
        via ``item[text_key]`` (a string); the query plus every item text are
        embedded in a SINGLE batch; cosine similarity scores each item. The
        same logarithmic Hebbian ``co_recall_count`` boost as the triple
        reranker applies (a no-op for items without that field).

        Returns shallow copies sorted by score descending (stable on the
        original index for ties), each with ``attention_score`` (rounded
        float in [-1, 1]) and ``attention_rank`` (1-based) injected. The
        input list and its dicts are never mutated.

        Pure, synchronous, and fail-open at every boundary: empty items /
        ``embedder is None`` / empty-or-non-str ``context_text`` / embed
        exception / wrong embed shape / zero-norm query vector all return the
        input unchanged (sliced to ``top_k``). Safe to call from the chat
        hot loop — a broken embedder degrades to the input order, never raises.
        """
        if not items or embedder is None:
            return items[:top_k] if top_k else items
        if not context_text or not isinstance(context_text, str):
            return items[:top_k] if top_k else items

        import math

        try:
            texts = [str(it.get(text_key, "")) for it in items]
            # Single batch embed: query/context + every item text in one call
            all_vecs = list(embedder.embed([context_text, *texts]))
        except Exception:
            log.debug("rerank_texts_by_attention: embedder failed, falling back to original order", exc_info=True)
            return items[:top_k] if top_k else items

        if len(all_vecs) != len(items) + 1:
            log.debug("rerank_texts_by_attention: embedder returned wrong shape, skipping")
            return items[:top_k] if top_k else items

        # Pure-Python cosine — no numpy dep. Caller contract: every vector
        # is an iterable of floats (list, tuple, or numpy ndarray all work
        # via float() coercion).
        ctx_vec = [float(x) for x in all_vecs[0]]
        ctx_sq = sum(v * v for v in ctx_vec)
        if ctx_sq <= 0.0:
            return items[:top_k] if top_k else items
        ctx_norm = math.sqrt(ctx_sq)

        scored: list[tuple[float, int, dict]] = []
        for idx, (it, raw_vec) in enumerate(zip(items, all_vecs[1:], strict=False)):
            try:
                vec = [float(x) for x in raw_vec]
            except (TypeError, ValueError):
                vec = []
            if not vec or len(vec) != len(ctx_vec):
                score = 0.0
            else:
                vec_sq = sum(v * v for v in vec)
                if vec_sq <= 0.0:
                    score = 0.0
                else:
                    dot = sum(a * b for a, b in zip(ctx_vec, vec, strict=False))
                    score = dot / (ctx_norm * math.sqrt(vec_sq))
            # Phase 6D Hebbian boost: items that are frequently co-recalled
            # with other items get a small logarithmic score bump. Saturates
            # quickly (max ~0.13) — enough to break ties between equally
            # relevant items, never enough to override a better embedding
            # match. A no-op for items without a ``co_recall_count``.
            co_recall = int(it.get("co_recall_count", 0) if isinstance(it, dict) else 0)
            if co_recall > 0:
                score += math.log2(1 + co_recall) / 100.0
            scored.append((score, idx, it))

        # Sort by score descending; stable on original index for ties
        scored.sort(key=lambda x: (-x[0], x[1]))

        out: list[dict] = []
        for rank, (score, _idx, original) in enumerate(scored, start=1):
            # Shallow-copy the item so we don't mutate the input
            new_it = dict(original)
            new_it["attention_score"] = round(score, 4)
            new_it["attention_rank"] = rank
            out.append(new_it)

        if top_k:
            out = out[:top_k]
        return out

    # ── Phase 6G/H: Counterfactual + dream review surfaces ──

    def list_rejected_hypotheses(
        self,
        *,
        limit: int = 50,
        since_iso: str | None = None,
    ) -> list[dict]:
        """Return rejected hypotheses (the counterfactual layer) for review.

        Each entry is shaped to be human-readable: subject + predicate +
        object as display strings, the rejection reason from
        situational_context, the defeating-evidence episode IDs, and
        provenance metadata. Sorted newest-first by ``last_accessed``
        so the user sees recent rejections at the top.

        Returns at most ``limit`` entries. ``since_iso`` filters to
        rejections that happened on or after the given ISO timestamp
        (matched against the triple's ``last_accessed``, which gets
        bumped on the rejection write).

        TTL-cached (P1.5 Phase D) + invalidated on every mutation. The
        /proposals aggregator polls this every 8s; without the cache
        every poll walked the counterfactual layer's index intersection
        and rebuilt the entire dict-list. Pure read (no side effects)
        so caching is safe.

        This is the audit surface for "things the agent considered and
        explicitly rejected, with the evidence that defeated them" --
        the gap that pure vector-memory systems cannot answer at all.
        """
        return self._read_arg_keyed_cache(
            cache_attr="_rejected_hypotheses_cache",
            lock=self._rejected_hypotheses_cache_lock,
            key=(limit, since_iso or ""),
            compute=lambda: self._compute_rejected_hypotheses(
                limit=limit, since_iso=since_iso,
            ),
        )

    def _compute_rejected_hypotheses(
        self,
        *,
        limit: int,
        since_iso: str | None,
    ) -> list[dict]:
        """Compute rejected-hypotheses list. Pure read — no caching, no mutation."""
        out: list[dict] = []
        # P2.6: candidate set comes from the by_epistemic_status index intersected
        # with by_layer[counterfactual] AND active_set. Typically very small (most
        # vaults have <100 rejected_hypothesis triples), so this is O(K) over the
        # candidate set rather than O(N) over the full triple table.
        candidate_idxs = (
            self._index.by_epistemic_status.get("rejected_hypothesis", set())
            & self._index.by_layer.get("counterfactual", set())
            & self._index.active_set
        )
        for idx in candidate_idxs:
            try:
                t = self._triples[idx]
            except IndexError:  # defensive — index drift shouldn't happen
                continue
            if since_iso and (t.get("last_accessed") or "") < since_iso:
                continue
            ctx = t.get("situational_context") or {}
            subj_name = self._registry.get_name(t.get("subject", ""))
            obj_slug = t.get("object")
            obj_display = (
                self._registry.get_name(obj_slug) if obj_slug
                else (t.get("object_literal") or "")
            )
            out.append({
                "id": t.get("id"),
                "subject": subj_name,
                "predicate": (t.get("predicate") or "").replace("_", " "),
                "object": obj_display,
                "rejection_reason": ctx.get("rejection_reason"),
                # Two writer generations: REM stamps resolved TRIPLE ids since
                # 2026-08-23; pre-existing rows would carry episode strings.
                "defeating_evidence": (
                    ctx.get("defeating_evidence_triples")
                    or ctx.get("defeating_evidence_episodes", [])
                ),
                "rejected_at": t.get("last_accessed"),
                "original_authority": t.get("authority"),
                "original_source_files": t.get("source_files", []),
            })
        # Sort by triple id descending -- ids are monotonic and survive
        # the case where multiple rejections happen in the same wall-clock
        # second (which would otherwise tie on ``rejected_at``).
        out.sort(key=lambda r: r.get("id") or 0, reverse=True)
        return out[:limit]

    def restore_rejected_hypothesis(self, triple_id: int) -> bool:
        """Move a rejected hypothesis back to the neocortical layer.

        User action: "actually I think the agent was wrong to reject this".
        Restores the triple to ``system_layer=neocortical``,
        ``epistemic_status=contested`` (NOT verified — just back in play
        for further evidence), and clears the rejection metadata from
        situational_context.

        Returns True if the restoration happened, False if the triple
        wasn't a rejected hypothesis.
        """
        for t in self._triples:
            if t.get("id") != triple_id:
                continue
            if (
                t.get("system_layer") != "counterfactual"
                or t.get("epistemic_status") != "rejected_hypothesis"
            ):
                return False
            t["system_layer"] = "neocortical"
            t["epistemic_status"] = "contested"
            ctx = t.get("situational_context") or {}
            if isinstance(ctx, dict):
                ctx.pop("rejection_reason", None)
                ctx.pop("defeating_evidence_episodes", None)
                ctx.pop("defeating_evidence_triples", None)
                t["situational_context"] = ctx
            t["last_accessed"] = _now_iso()
            self._refresh_indexed_fields(t)  # P2.6: layer + epistemic_status changed
            self._dirty = True
            return True
        return False

    def dream_review_queue(
        self,
        *,
        min_effective_weight: float = 0.5,
        limit: int = 50,
        layer: str = "neocortical",
    ) -> list[dict]:
        """Return high-importance dream-extracted triples for user review.

        Phase 6H -- the surface for "the agent thinks these things; do
        you confirm them?". Filters to triples that:

          1. Live in the requested layer (default neocortical -- the
             dream phases' main output target).
          2. Have ``authority=system`` (auto-extracted) and not yet
             verified (``epistemic_status`` in believed/uncertain).
          3. Have ``effective_weight >= min_effective_weight`` so the
             user reviews the *most consequential* dream beliefs first
             rather than getting drowned in noise.
          4. Carry a ``notes`` field (which the dream handlers populate
             with rationale strings) -- this is the "I have something
             to defend with" filter.

        Sorted by effective_weight descending. Each entry is shaped
        for human review: subject/predicate/object as display strings,
        the rationale notes, source provenance, and the metrics that
        explain why the agent surfaced this for review.

        TTL-cached (P1.5 Phase D) + invalidated on every mutation.
        The /proposals aggregator polls this; dream phases mutating
        the graph (write a triple, confirm/reject a belief, etc.) flow
        through the _dirty setter which drops the cache so the next
        poll sees fresh state. Pure read (no side effects) so caching
        is safe.

        This closes the "no human review of auto-written memories"
        gap that the OpenClaw analysis flagged. The user reviews the
        top-N most-load-bearing dream beliefs and confirms or rejects
        them; everything else is either decayed by temporal weight or
        cascades when a dependency is corrected.
        """
        return self._read_arg_keyed_cache(
            cache_attr="_dream_review_cache",
            lock=self._dream_review_cache_lock,
            key=(min_effective_weight, limit, layer),
            compute=lambda: self._compute_dream_review_queue(
                min_effective_weight=min_effective_weight,
                limit=limit,
                layer=layer,
            ),
        )

    def _compute_dream_review_queue(
        self,
        *,
        min_effective_weight: float,
        limit: int,
        layer: str,
    ) -> list[dict]:
        """Compute dream-review list. Pure read — no caching, no mutation."""
        # P2.6: candidate set is the intersection of by_authority[system],
        # by_epistemic_status[believed]∪[uncertain], by_layer[layer], and
        # active_set. The biggest set in practice is by_authority[system]
        # (most dream-extracted triples), but the intersection is typically
        # <1% of the full triple table — so this is O(K) over candidates
        # rather than O(N) over the full graph.
        epistemic_idxs = (
            self._index.by_epistemic_status.get("believed", set())
            | self._index.by_epistemic_status.get("uncertain", set())
        )
        candidate_idxs = (
            self._index.by_authority.get("system", set())
            & epistemic_idxs
            & self._index.by_layer.get(layer, set())
            & self._index.active_set
        )
        candidates = []
        for idx in candidate_idxs:
            try:
                t = self._triples[idx]
            except IndexError:  # defensive — index drift shouldn't happen
                continue
            ew = t.get("effective_weight")
            if ew is None or ew < min_effective_weight:
                continue
            if not t.get("notes"):
                continue
            candidates.append(t)
        candidates.sort(key=lambda x: x.get("effective_weight") or 0.0, reverse=True)
        candidates = candidates[:limit]

        out: list[dict] = []
        for t in candidates:
            subj_name = self._registry.get_name(t.get("subject", ""))
            obj_slug = t.get("object")
            obj_display = (
                self._registry.get_name(obj_slug) if obj_slug
                else (t.get("object_literal") or "")
            )
            out.append({
                "id": t.get("id"),
                "subject": subj_name,
                "predicate": (t.get("predicate") or "").replace("_", " "),
                "object": obj_display,
                "knowledge_type": t.get("knowledge_type"),
                "epistemic_status": t.get("epistemic_status"),
                "confidence": t.get("confidence"),
                "effective_weight": t.get("effective_weight"),
                "rationale_notes": list(t.get("notes", [])),
                "source_files": list(t.get("source_files", [])),
                "justified_by": list(t.get("justified_by", [])),
                "first_seen": t.get("first_seen", t.get("source_date", "")),
            })
        return out

    def stale_review_queue(
        self,
        *,
        max_effective_weight: float = 0.15,
        min_age_days: int = 180,
        layer: str = "neocortical",
        limit: int = 30,
    ) -> list[dict]:
        """Low-weight, aged, never-recalled, non-user-confirmed triples — the
        RETRACTION candidates for the governed forgetting loop (E3). The mirror
        of :meth:`dream_review_queue` on the LOW end: instead of "confirm this
        high-confidence belief?", it asks "this belief has decayed to near-zero
        weight, was never recalled, and no user ever confirmed it — retract
        it?". Pure read, no mutation.

        Surfaced in the unified proposals inbox; the user's EXISTING dream-review
        REJECT action retracts the triple (:meth:`reject_dream_belief`, which
        also cascades to dependents) and CONFIRM keeps + re-verifies it
        (:meth:`confirm_dream_belief`) — so the agent proposes forgetting but the
        human decides. Never auto-applied. Never surfaces ``authority="explicit"``
        (the never-over-reject-explicit rail): a user-confirmed fact can decay in
        weight but is never proposed for retraction.

        A candidate must be ALL of: low ``effective_weight``, old (no recent
        verification), never queried (``access_count`` AND ``co_recall_count``
        both 0), and not user-confirmed. Conservative by construction — the
        weakest + oldest surface first.
        """
        now = datetime.now(UTC)
        candidate_idxs = (
            self._index.by_layer.get(layer, set())
            & self._index.active_set
        )
        candidates: list[tuple[dict, float, int]] = []
        for idx in candidate_idxs:
            try:
                t = self._triples[idx]
            except IndexError:  # defensive — index drift shouldn't happen
                continue
            if t.get("authority") == "explicit":
                continue  # never propose retracting a user-confirmed fact
            ew = t.get("effective_weight")
            if ew is None or ew >= max_effective_weight:
                continue
            if t.get("access_count") or t.get("co_recall_count"):
                continue  # ever queried / co-recalled → still in use, keep
            ref = t.get("last_verified") or t.get("source_date") or t.get("first_seen")
            age_days: int | None = None
            if ref:
                try:
                    ref_dt = datetime.fromisoformat(str(ref).replace("Z", "+00:00"))
                    if ref_dt.tzinfo is None:
                        ref_dt = ref_dt.replace(tzinfo=UTC)
                    age_days = max(0, (now - ref_dt).days)
                except ValueError:
                    age_days = None
            if age_days is None or age_days < min_age_days:
                continue
            candidates.append((t, float(ew), age_days))
        # weakest first, then oldest
        candidates.sort(key=lambda x: (x[1], -x[2]))
        candidates = candidates[:limit]

        out: list[dict] = []
        for t, ew, age_days in candidates:
            subj_name = self._registry.get_name(t.get("subject", ""))
            obj_slug = t.get("object")
            obj_display = (
                self._registry.get_name(obj_slug) if obj_slug
                else (t.get("object_literal") or "")
            )
            out.append({
                "id": t.get("id"),
                "subject": subj_name,
                "predicate": (t.get("predicate") or "").replace("_", " "),
                "object": obj_display,
                "effective_weight": ew,
                "age_days": age_days,
                "epistemic_status": t.get("epistemic_status"),
                "knowledge_type": t.get("knowledge_type"),
                "last_verified": t.get("last_verified"),
            })
        return out

    def redundant_edge_review_queue(
        self,
        *,
        layer: str = "neocortical",
        limit: int = 30,
    ) -> list[dict]:
        """Generic ``related_to`` edges made REDUNDANT by a specific-predicate
        edge between the SAME endpoints — the structural half of E3's
        near-duplicate merge, realized as RETRACTION of the redundant generic
        edge. When ``(A, works_on, B)`` exists, a coexisting ``(A, related_to,
        B)`` carries no additional information: the specific edge already states
        the relationship, and a co-occurrence's justification is weak — not
        worth a justified_by merge. So the agent proposes retiring the redundant
        ``related_to`` edge. Pure read, no mutation.

        Same governed flow + safety rails as :meth:`stale_review_queue`: surfaced
        in the unified inbox; REJECT retracts the redundant edge
        (:meth:`reject_dream_belief`), APPROVE keeps + re-verifies it (the user
        vouches the generic link matters) — either way it leaves the scan. Never
        surfaces ``authority="explicit"``. (TRUE semantic merge of two DISTINCT
        specific edges — ``dark_mode`` ≈ ``dark_theme`` — needs embedding
        similarity + a justified_by union and is deferred to the E3 embedding
        slice; this covers only the deterministic generic-subsumed-by-specific
        class, which is the legacy ``related_to`` residue.)
        """
        from collections import defaultdict
        groups: dict[tuple, list[dict]] = defaultdict(list)
        idxs = self._index.by_layer.get(layer, set()) & self._index.active_set
        for idx in idxs:
            try:
                t = self._triples[idx]
            except IndexError:  # defensive — index drift shouldn't happen
                continue
            subj = t.get("subject")
            obj_key = t.get("object") or t.get("object_literal")
            if not subj or obj_key is None:
                continue
            groups[(subj, obj_key)].append(t)

        out: list[dict] = []
        for (subj, obj_key), edges in groups.items():
            if len(edges) < 2:
                continue
            preds = {e.get("predicate") for e in edges}
            has_specific = bool(preds - _PURE_RELATIONSHIP_PREDICATES)
            if not has_specific or "related_to" not in preds:
                continue
            # the specific predicate(s) that subsume the generic edge
            specific = sorted(p for p in preds if p not in _PURE_RELATIONSHIP_PREDICATES)
            for e in edges:
                if e.get("predicate") != "related_to":
                    continue
                if e.get("authority") == "explicit":
                    continue  # never auto-propose retiring a user-confirmed edge
                subj_name = self._registry.get_name(subj)
                obj_display = self._registry.get_name(obj_key) or (
                    e.get("object_literal") or obj_key
                )
                out.append({
                    "id": e.get("id"),
                    "subject": subj_name,
                    "predicate": "related to",
                    "object": obj_display,
                    "effective_weight": e.get("effective_weight"),
                    "subsumed_by": specific,
                    "epistemic_status": e.get("epistemic_status"),
                })
                if len(out) >= limit:
                    return out
        return out

    def confirm_dream_belief(self, triple_id: int) -> bool:
        """User action: promote a dream-extracted belief to verified.

        Bumps the triple's authority from ``system`` to ``explicit``,
        sets ``epistemic_status=verified``, and updates ``last_verified``
        to now. The user has reviewed the agent's auto-extracted belief
        and confirmed it. Returns True on success, False if the triple
        doesn't exist or isn't a dream-extractable target (already
        verified, wrong authority, etc.).
        """
        for t in self._triples:
            if t.get("id") != triple_id:
                continue
            if t.get("authority") not in ("system", "inferred"):
                return False
            if t.get("epistemic_status") in ("verified", "retracted", "rejected_hypothesis"):
                return False
            t["authority"] = "explicit"
            t["epistemic_status"] = "verified"
            t["last_verified"] = _now_iso()
            # Bayesian: user confirmation is strong positive evidence.
            # Add evidence equivalent to 5 positive observations.
            _ca = t.get("conf_alpha")
            _cb = t.get("conf_beta")
            if _ca is not None and _cb is not None:
                t["conf_alpha"] = _ca + 5.0
                t["confidence"] = t["conf_alpha"] / (t["conf_alpha"] + _cb)
            self._refresh_indexed_fields(t)  # P2.6: authority + epistemic_status changed
            # Reweight-on-confirm: verified > believed epistemic factor + the
            # +5 evidence bump both raise the weight — recompute now so the
            # freshly-confirmed belief ranks correctly instead of waiting for
            # the weekly batch reweight.
            self._reweight_triple(t)
            self._dirty = True
            return True
        return False

    def reject_dream_belief(self, triple_id: int, *, reason: str = "") -> bool:
        """User action: reject a dream-extracted belief.

        Fully retracts the triple — sets BOTH ``status="retracted"`` and
        ``epistemic_status="retracted"`` (2026-07-06 audit RC5). This is the
        load-bearing fix: the serve gate and every index key off ``status``
        (``active_set`` membership in :class:`TripleIndex`, ``query_entity``'s
        ``status not in (active, contested)`` guard, the ``/api/graph`` edge
        filter), NOT ``epistemic_status``. Setting only ``epistemic_status``
        — as this method did before — left the rejected belief STILL in
        ``active_set``, so it kept being served into the chat prompt and kept
        rendering in the graph until the next weekly reweight happened to
        recompute it. Now the rejection takes effect immediately.

        Records the rejection reason in situational_context, stamps the
        bi-temporal ``t_expired`` + ``last_verified``, and cascades along
        justification chains so triples that depended on this belief are
        downgraded — matching the four other retraction paths
        (``_retract_file_contributions``, sweep, delete, supersede) instead
        of being the lone half-retraction. Returns True on success.

        Distinct from ``restore_rejected_hypothesis`` (which moves a
        REM-rejected hypothesis BACK to active). This action moves an
        active dream belief OUT, in the opposite direction.
        """
        for t in self._triples:
            if t.get("id") != triple_id:
                continue
            if t.get("epistemic_status") == "retracted" or t.get("status") == "retracted":
                return False
            now = _now_iso()
            t["status"] = "retracted"
            t["epistemic_status"] = "retracted"
            t["last_verified"] = now
            ctx = t.get("situational_context") or {}
            if not isinstance(ctx, dict):
                ctx = {}
            if reason:
                ctx["user_rejection_reason"] = reason
            ctx["user_rejected_at"] = now
            t["situational_context"] = ctx
            # E4: resolve a stranded pending PREDICTION on retraction. A pending
            # prediction is a neocortical triple flagged
            # ``prediction_outcome="pending"``; ``list_pending()`` filters to
            # ``status="active"``, so once retracted the engine can NEVER reach
            # it — yet ``stats()`` walks all triples with no status filter and
            # keeps counting it as pending forever (inflating the tally, skewing
            # accuracy). Retraction IS direct evidence the predicted belief was
            # wrong, so mark it ``"surprising"`` (the terminal value the engine's
            # ``surprising`` verdict + ``prune_stale`` use; counted in
            # total_resolved). Plain string — no import, avoids a graph→
            # predictions cycle.
            if t.get("prediction_outcome") == "pending":
                t["prediction_outcome"] = "surprising"
            # Phase 7 bi-temporal: stamp system-time expiry on user retraction.
            t["t_expired"] = now
            # P2.6: status + epistemic_status changed → drops from active_set.
            self._refresh_indexed_fields(t)
            # Cascade: downgrade triples whose justification was this belief.
            # (The old docstring CLAIMED this ran "on every status change" —
            # nothing ever called propagate_change on this path; now it does.)
            try:
                self.propagate_change(triple_id)
            except Exception:  # noqa: BLE001 — cascade is best-effort, never blocks the retraction
                log.debug("reject_dream_belief cascade failed for #%d", triple_id, exc_info=True)
            self._dirty = True
            return True
        return False

    def retract_entity_facts(
        self,
        entity: str,
        *,
        predicate: str | None = None,
        object_contains: str | None = None,
        reason: str = "",
        max_matches: int = 25,
        dry_run: bool = False,
    ) -> dict | None:
        """User-initiated forget (E7 tail, 2026-07-20): retract the SERVED
        facts touching *entity*, optionally narrowed by predicate and/or an
        object substring.

        This is governed forgetting, not erasure: each match goes through
        :meth:`reject_dream_belief` — the full tombstone shape (status +
        epistemic_status ``retracted``, ``t_expired``, justification cascade,
        pending-prediction resolution) — so the E7 re-learn guard blocks
        auto-resurrection while an explicit re-teach can still revive.
        Irreversible removal stays with the user-only privacy routes
        (``/api/privacy/forget/...``) by design.

        Blast radius is capped: more than *max_matches* matches returns the
        honest count + a sample and retracts NOTHING — the caller must
        narrow. ``dry_run`` previews without mutation. Returns None when the
        entity doesn't resolve; otherwise a Rule-20-true summary dict.
        """
        name = (entity or "").strip()
        if not name:
            return None
        slug = self._registry.resolve(name)
        if slug is None and name in self._registry.entities:
            slug = name
        if slug is None:
            return None

        pred = (predicate or "").strip().lower() or None
        needle = (object_contains or "").strip().lower() or None
        matches: list[dict] = []
        for t in self._triples:
            if t.get("status") not in ("active", "contested"):
                continue
            if t.get("subject") != slug and t.get("object") != slug:
                continue
            if pred and str(t.get("predicate", "")).lower() != pred:
                continue
            if needle:
                hay = f"{t.get('object') or ''} {t.get('object_literal') or ''}".lower()
                if needle not in hay:
                    continue
            matches.append(t)

        def _preview(rows: list[dict]) -> list[dict]:
            return [
                {
                    "id": r.get("id"),
                    "subject": r.get("subject"),
                    "predicate": r.get("predicate"),
                    "object": r.get("object") if r.get("object") is not None
                    else r.get("object_literal"),
                    "authority": r.get("authority"),
                }
                for r in rows
            ]

        if len(matches) > max_matches and not dry_run:
            return {
                "entity": slug,
                "matched": len(matches),
                "retracted": 0,
                "needs_narrowing": True,
                "sample": _preview(matches[:10]),
            }
        if dry_run:
            return {
                "entity": slug,
                "matched": len(matches),
                "retracted": 0,
                "dry_run": True,
                "facts": _preview(matches),
            }

        retracted = 0
        for t in matches:
            if self.reject_dream_belief(
                t.get("id"), reason=reason or "user_forget_request",
            ):
                retracted += 1
        if retracted:
            try:
                self.save()
            except Exception:  # noqa: BLE001 — retraction stands even if persist lags
                log.warning("retract_entity_facts: save failed", exc_info=True)
        return {
            "entity": slug,
            "matched": len(matches),
            "retracted": retracted,
            "facts": _preview(matches),
        }

    def add_corroboration_sources(
        self,
        triple_id: int,
        citations: list,
    ) -> dict:
        """Merge new corroboration sources into a triple's situational_context.

        Citations may be ``dict`` entries with a ``url`` key (the shape returned
        by :class:`PerplexityClient`), plain URL strings, or a mix. Non-string,
        empty, or URL-less entries are silently dropped — only canonical URL
        strings count toward corroboration.

        Sources accumulate ACROSS research calls. The triple's
        ``situational_context.corroboration_sources`` is a list of unique URL
        strings; this helper merges new URLs in (dedup by exact URL match).
        Returns ``{"added": int, "total": int, "distinct_domains": int}``.

        Returns ``{"added": 0, "total": 0, "distinct_domains": 0}`` on missing
        triple / non-list citations / corrupt situational_context — fail-open
        so the caller's research pipeline never breaks because corroboration
        bookkeeping had a bad day.

        Smart add #6 (plan-research-perplexity.md S4) — pairs with
        :meth:`promote_if_corroborated` to auto-promote ``believed`` triples
        to ``verified`` once cross-domain evidence accumulates.
        """
        if not isinstance(citations, list):
            return {"added": 0, "total": 0, "distinct_domains": 0}

        # Find the triple.
        triple: dict | None = None
        for t in self._triples:
            if t.get("id") == triple_id:
                triple = t
                break
        if triple is None:
            return {"added": 0, "total": 0, "distinct_domains": 0}

        # Pull existing sources from situational_context.
        ctx = triple.get("situational_context")
        if not isinstance(ctx, dict):
            ctx = {}
            triple["situational_context"] = ctx
        existing = ctx.get("corroboration_sources")
        if not isinstance(existing, list):
            existing = []
        existing_set = {u for u in existing if isinstance(u, str) and u}

        # Extract URL strings from citations.
        new_urls: list[str] = []
        for entry in citations:
            url: str | None = None
            if isinstance(entry, str):
                url = entry.strip()
            elif isinstance(entry, dict):
                raw = entry.get("url")
                if isinstance(raw, str):
                    url = raw.strip()
            if url and url not in existing_set:
                new_urls.append(url)
                existing_set.add(url)

        # Merge — preserve order: existing first, then newly added.
        if new_urls:
            merged = [u for u in existing if isinstance(u, str) and u] + new_urls
            ctx["corroboration_sources"] = merged
            self._dirty = True
            total_list = merged
        else:
            total_list = [u for u in existing if isinstance(u, str) and u]
            # Normalize the field even when nothing new — guarantees future
            # callers see a list, not None / missing.
            if not isinstance(existing, list):
                ctx["corroboration_sources"] = total_list

        # Distinct-domain count via netloc of each URL.
        from urllib.parse import urlparse as _urlparse
        domains: set[str] = set()
        for url in total_list:
            try:
                netloc = _urlparse(url).netloc.lower()
            except Exception:
                netloc = ""
            if netloc:
                # Strip leading "www." so blog.example.com and example.com
                # don't both inflate distinct-domain counts via the www
                # alias prefix. Subdomain heuristics beyond that are out
                # of scope — `blog.medium.com` and `medium.com` ARE two
                # different netlocs and the user's tunable threshold
                # (min_distinct_domains) is the right knob to lean on.
                if netloc.startswith("www."):
                    netloc = netloc[4:]
                domains.add(netloc)

        return {
            "added": len(new_urls),
            "total": len(total_list),
            "distinct_domains": len(domains),
        }

    def promote_if_corroborated(
        self,
        triple_id: int,
        *,
        min_sources: int = 3,
        min_domains: int = 2,
    ) -> tuple[bool, dict]:
        """Auto-promote ``believed`` → ``verified`` when cross-domain corroboration accumulates.

        Reads ``situational_context.corroboration_sources`` (populated via
        :meth:`add_corroboration_sources`) and counts distinct domains. If
        BOTH thresholds are met AND the triple is currently ``believed`` AND
        authority is ``system`` (research-derived, not user-confirmed), the
        triple is promoted to ``verified`` and ``last_verified`` is set to now.

        Returns ``(promoted, info)`` where ``info`` always carries:
          - ``sources_count``: total unique URLs corroborating
          - ``distinct_domains``: number of distinct domains
          - ``min_sources_required``, ``min_domains_required``: the thresholds applied
          - ``status_before`` / ``status_after``: epistemic_status snapshot
          - ``reason`` (when ``promoted=False``): why the promotion didn't fire
            (``"unknown_triple"``, ``"under_threshold"``, ``"already_verified"``,
            ``"wrong_authority"``, ``"wrong_status"``, ``"rejected_hypothesis"``).

        Idempotent — calling on an already-verified triple returns
        ``(False, {"reason": "already_verified", ...})`` without mutation.

        Smart add #6 (plan-research-perplexity.md S4) — the auto-promotion
        loop. User confirmation via ``/memory review`` (``confirm_dream_belief``)
        and corroboration both reach the same end state (``verified``); the
        difference is corroboration is automatic + reversible (the underlying
        sources are recorded in ``situational_context``), while user
        confirmation also bumps authority to ``explicit``.
        """
        info: dict = {
            "sources_count": 0,
            "distinct_domains": 0,
            "min_sources_required": int(min_sources),
            "min_domains_required": int(min_domains),
            "status_before": "",
            "status_after": "",
        }

        # Find the triple.
        triple: dict | None = None
        for t in self._triples:
            if t.get("id") == triple_id:
                triple = t
                break
        if triple is None:
            info["reason"] = "unknown_triple"
            return False, info

        info["status_before"] = triple.get("epistemic_status", "")
        info["status_after"] = info["status_before"]

        # Refuse rejected hypotheses outright — those were rejected on
        # purpose, citation accumulation must not undo the rejection.
        if triple.get("epistemic_status") == "rejected_hypothesis":
            info["reason"] = "rejected_hypothesis"
            return False, info

        # Already verified (or stronger) — idempotent no-op.
        if triple.get("epistemic_status") == "verified":
            info["reason"] = "already_verified"
            return False, info

        # Authority gate: only research-derived triples auto-promote via
        # corroboration. Inferred triples lack source-of-truth provenance;
        # explicit triples are user-confirmed (already strong) or being
        # downgraded by belief revision (don't fight that).
        if triple.get("authority") != "system":
            info["reason"] = "wrong_authority"
            return False, info

        # Status gate: only believed → verified. Skip uncertain (belief
        # revision flagged them), contested (multiple sources disagree —
        # corroboration of one position doesn't break the contest),
        # superseded / retracted (already settled).
        if triple.get("epistemic_status") != "believed":
            info["reason"] = "wrong_status"
            return False, info

        # Count distinct sources + domains.
        ctx = triple.get("situational_context") or {}
        sources = ctx.get("corroboration_sources") if isinstance(ctx, dict) else None
        if not isinstance(sources, list):
            sources = []
        unique_sources = {u for u in sources if isinstance(u, str) and u}

        from urllib.parse import urlparse as _urlparse
        domains: set[str] = set()
        for url in unique_sources:
            try:
                netloc = _urlparse(url).netloc.lower()
            except Exception:
                netloc = ""
            if netloc:
                if netloc.startswith("www."):
                    netloc = netloc[4:]
                domains.add(netloc)

        info["sources_count"] = len(unique_sources)
        info["distinct_domains"] = len(domains)

        # Threshold gate.
        if (
            len(unique_sources) < int(min_sources)
            or len(domains) < int(min_domains)
        ):
            info["reason"] = "under_threshold"
            return False, info

        # All gates passed — promote.
        triple["epistemic_status"] = EpistemicStatus.VERIFIED.value
        triple["last_verified"] = _now_iso()
        info["status_after"] = EpistemicStatus.VERIFIED.value
        # Stamp a marker so future audits can see WHY this triple is verified
        # without walking corroboration_sources. Keeps the audit cheap.
        if isinstance(ctx, dict):
            ctx["corroboration_promoted_at"] = _now_iso()
        self._refresh_indexed_fields(triple)  # P2.6: epistemic_status changed
        self._dirty = True
        return True, info

    def entity_affective_map(self) -> dict[str, dict]:
        """Return per-entity aggregate affective weight for heat map visualization.

        Walks all active triples and computes, for each entity that appears
        as subject or object, the maximum affective_weight across its
        triples. Max (not mean) because one deeply emotional fact about
        a person matters more than ten neutral logistics — the heat map
        should highlight "this entity is emotionally significant" not
        "this entity has many triples."

        Returns::

            {
                "entity-slug": {
                    "name": "Display Name",
                    "entity_type": "person",
                    "max_affective": 0.8,
                    "triple_count": 5,
                },
                ...
            }

        Only entities with at least one triple carrying affective_weight > 0
        are included (keeps the response small for large graphs).
        """
        entity_data: dict[str, dict] = {}
        for t in self._triples:
            if t.get("status") != "active":
                continue
            aw = float(t.get("affective_weight", 0.0) or 0.0)
            for slug_key in ("subject", "object"):
                slug = t.get(slug_key)
                if not slug:
                    continue
                if slug not in entity_data:
                    entity_data[slug] = {
                        "name": self._registry.get_name(slug),
                        "entity_type": self._registry.entities.get(slug, {}).get("entity_type", "thing"),
                        "max_affective": 0.0,
                        "triple_count": 0,
                    }
                entry = entity_data[slug]
                entry["triple_count"] += 1
                if aw > entry["max_affective"]:
                    entry["max_affective"] = aw
        # Filter to only entities with affect > 0
        return {
            slug: data for slug, data in entity_data.items()
            if data["max_affective"] > 0.0
        }

    def resolve_by_description(
        self,
        description: str,
        embedder: object | None,
        *,
        top_k: int = 5,
        min_score: float = 0.3,
    ) -> list[dict]:
        """Find candidate entity slugs that match a free-text description.

        Real cognition resolves names by content, not by symbol address.
        Asking "the engineer who helped me with the migration" should
        ideally land on Sarah Chen even if "engineer" and "migration"
        aren't in her canonical name. We do this by embedding the
        description and the textual handle of every entity in the
        registry, then ranking by cosine similarity.

        Returns a list of dicts shaped::

            {"slug": "sarah-chen", "name": "Sarah Chen",
             "entity_type": "person", "score": 0.71, "rank": 1}

        Filtered by ``min_score`` (cosine similarity floor — anything
        below is too weak to be useful) and capped at ``top_k``. Returns
        an empty list if the embedder is missing, the description is
        empty, or no entities clear the floor.

        This is a complement to ``EntityRegistry.resolve()`` (which does
        exact / alias / fuzzy lookup on names). Call this when ``resolve()``
        returns None, OR proactively at chat time to surface "you might
        also mean" candidates for ambiguous references.

        The method does NOT mutate the graph. It is safe to call from any
        code path. Pure read-only resolution.
        """
        if not description or not isinstance(description, str):
            return []
        if embedder is None:
            return []

        # J4 (2026-07-20): embed ONLY the description and rank against the
        # registry's F1-persisted per-slug vector cache. The pre-J4 body
        # embedded EVERY entity handle per call (~9K texts through Ollama) —
        # which, once the J1 layer budget landed, timed out the whole graph
        # layer every turn: description-resolve silently never contributed.
        # Entities not yet cached skip this call; the F1 backfill converges
        # coverage (~2 days on a full vault), and a cache-miss entity is
        # still reachable via the exact/alias/fuzzy tiers.
        try:
            vecs = list(embedder.embed([description]))
        except Exception:
            log.debug("resolve_by_description: embedder failed", exc_info=True)
            return []
        if not vecs:
            return []

        ranked = self._registry.rank_by_embedding(
            list(vecs[0]), top_k=top_k, min_score=min_score,
        )
        if not ranked:
            return []

        entities = self._registry.entities
        out = []
        for rank, (slug, score) in enumerate(ranked, start=1):
            ent = entities.get(slug) or {}
            out.append({
                "slug": slug,
                "name": ent.get("canonical_name", slug),
                "entity_type": ent.get("entity_type", "thing"),
                "score": round(score, 4),
                "rank": rank,
            })
        return out

    def _run_inference(
        self,
        subject: str,
        predicate: str,
        obj: str,
        subj_slug: str,
        obj_slug: str,
        subject_type: str,
        object_type: str,
        source_file: str,
        source_date: str,
    ) -> None:
        """Execute inference rules for a newly added triple.

        Inferred triples get authority=inferred, epistemic_status=believed,
        and justified_by pointing to the source triple that triggered the inference.
        This creates a proper justification chain for epistemic cascading.
        """
        # Find the source triple ID (the one we just added that triggered
        # inference). P2.6 perf (2026-05-12) — route through ``by_subject``
        # index. The legacy ``reversed(self._triples)`` scan was O(N)
        # over 7937 triples per inference-trigger; the index narrows to
        # the typically-handful of triples for THIS subject. Same fail-
        # soft contract: empty index → empty scan → source_triple_id
        # stays None (no justification chain established).
        source_triple_id = None
        if self._index:
            candidate_idxs = self._index.by_subject.get(subj_slug, [])
            # Iterate newest-first to match the legacy `reversed(...)` semantic.
            for i in reversed(candidate_idxs):
                if not (0 <= i < len(self._triples)):
                    continue
                t = self._triples[i]
                if (t["subject"] == subj_slug and t["predicate"] == predicate
                        and t["status"] == "active"):
                    source_triple_id = t["id"]
                    break
        else:
            for t in reversed(self._triples):
                if (t["subject"] == subj_slug and t["predicate"] == predicate
                        and t["status"] == "active"):
                    source_triple_id = t["id"]
                    break

        rules = get_inferences(predicate)
        for rule in rules:
            if rule.swap:
                inf_subject, inf_obj = obj, subject
                inf_subj_type, inf_obj_type = object_type, subject_type
            else:
                inf_subject, inf_obj = subject, obj
                inf_subj_type, inf_obj_type = subject_type, object_type

            # add_triple handles dedup — if this inference already exists, it's a no-op
            inferred_id = self.add_triple(
                subject=inf_subject,
                predicate=rule.then_predicate,
                obj=inf_obj,
                authority="inferred",
                source_file=source_file,
                source_date=source_date,
                confidence=0.9,
                subject_type=inf_subj_type,
                object_type=inf_obj_type,
                epistemic_status="believed",
            )

            # Record justification dependency: inferred triple depends on source triple.
            # P2.6 perf (2026-05-12) — route through ``id_to_idx`` instead
            # of an O(N) walk to find a triple by id. The legacy scan was
            # the second-biggest source of cost per inference fire on a
            # large triple set. Fail-soft: when the index doesn't know
            # the inferred_id (race with concurrent dedup, broken index)
            # fall back to the legacy linear scan so the justification
            # chain is still established.
            if source_triple_id:
                idx = self._index.id_to_idx.get(inferred_id) if self._index else None
                if idx is not None and 0 <= idx < len(self._triples) and self._triples[idx]["id"] == inferred_id:
                    t = self._triples[idx]
                    justified_by = t.get("justified_by", [])
                    if source_triple_id not in justified_by:
                        justified_by.append(source_triple_id)
                        t["justified_by"] = justified_by
                else:
                    for t in self._triples:
                        if t["id"] == inferred_id:
                            justified_by = t.get("justified_by", [])
                            if source_triple_id not in justified_by:
                                justified_by.append(source_triple_id)
                                t["justified_by"] = justified_by
                            break

    def _detect_contradiction(
        self,
        subj_slug: str,
        predicate: str,
        obj_slug: str | None,
        obj_literal: str | None,
        new_authority: str,
        new_confidence: float,
        new_valid_from: str | None = None,
    ) -> dict | None:
        """Detect if a new triple contradicts an existing single-cardinality fact.

        For single-cardinality predicates (e.g., works_at), if a different object
        exists for the same subject, the old triple is superseded.

        **Temporal awareness**: when both triples have ``valid_from`` dates and
        the new date is later, this is **temporal succession** — the old fact
        was true in its time, the new fact is true now. The old triple gets
        ``valid_until`` set to the new triple's date but keeps its epistemic
        status as ``believed`` (not ``superseded``). This preserves history:
        "Alice worked at Acme (2020-2024)" and "Alice works at Google (2024-)"
        are both true, just at different times.

        Returns the superseded/succeeded triple dict, or None.
        """
        if not is_single_cardinality(predicate):
            return None

        # P2.6 perf (2026-05-12) — route through ``by_subject`` index
        # instead of an O(N) linear scan over the full triple list. On
        # Wolf's 7937-triple vault, the structural overlay's 50+ calls
        # to ``add_triple`` (each triggering _detect_contradiction)
        # spent 40+ seconds re-scanning the entire list per call. The
        # index gives O(K) where K = triples for THIS subject (~5-20).
        # Fail-soft: empty candidate list = no contradiction, same as
        # the legacy scan would have returned.
        candidate_idxs = self._index.by_subject.get(subj_slug, []) if self._index else None
        if candidate_idxs:
            candidates = (self._triples[i] for i in candidate_idxs if 0 <= i < len(self._triples))
        else:
            candidates = iter(self._triples) if self._index is None else iter(())

        for t in candidates:
            if t["status"] != "active":
                continue
            if t["subject"] != subj_slug or t["predicate"] != predicate:
                continue

            # Same subject + predicate, check if different object
            existing_obj = t.get("object") or t.get("object_literal")
            new_obj = obj_slug or obj_literal

            if existing_obj == new_obj:
                continue  # same fact, not a contradiction

            # ── Temporal succession check ──
            # If both triples have dates and the new one is later, this is
            # a temporal transition, not a contradiction. Close the old
            # triple's validity window without marking it epistemically wrong.
            existing_from = t.get("valid_from")
            if existing_from and new_valid_from and new_valid_from > existing_from:
                subj_name = self._registry.get_name(subj_slug)
                existing_obj_name = (
                    self._registry.get_name(t.get("object"))
                    if t.get("object") else t.get("object_literal", "?")
                )
                new_obj_name = (
                    self._registry.get_name(obj_slug)
                    if obj_slug else (obj_literal or "?")
                )
                log.info(
                    "Temporal succession: %s %s %s (%s) → %s (%s). "
                    "Closing old triple #%d validity window.",
                    subj_name, predicate, existing_obj_name, existing_from,
                    new_obj_name, new_valid_from, t["id"],
                )
                t["valid_until"] = new_valid_from
                # Keep epistemic_status unchanged — the old fact was true
                # in its time. Mark as _temporal_succession so the caller
                # knows this was a clean transition, not a conflict.
                self._dirty = True
                return {"_temporal_succession": True, "id": t["id"]}

            # ── Standard contradiction ──
            # Compare credibility. Higher authority × confidence wins.
            # If equal, newer wins.
            _auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
            existing_score = _auth_rank.get(t.get("authority", "inferred"), 0) * t.get("confidence", 0.8)
            new_score = _auth_rank.get(new_authority, 0) * new_confidence

            subj_name = self._registry.get_name(subj_slug)
            existing_obj_name = (
                self._registry.get_name(t.get("object"))
                if t.get("object") else t.get("object_literal", "?")
            )
            new_obj_name = (
                self._registry.get_name(obj_slug)
                if obj_slug else (obj_literal or "?")
            )

            if new_score < existing_score:
                log.info(
                    "Contradiction detected: %s %s %s (existing, score=%.2f) vs %s (new, score=%.2f). "
                    "Keeping existing — new triple is born superseded.",
                    subj_name, predicate, existing_obj_name, existing_score, new_obj_name, new_score,
                )
                return {"_reverse_supersede": True, "id": t["id"]}

            log.info(
                "Contradiction detected: %s %s %s (existing, score=%.2f) vs %s (new, score=%.2f). "
                "Superseding old triple #%d.",
                subj_name, predicate, existing_obj_name, existing_score, new_obj_name, new_score, t["id"],
            )

            # Supersede the old triple
            t["status"] = "superseded"
            t["superseded_by"] = self._peek_triple_id()
            t["valid_until"] = _now_iso()
            t["epistemic_status"] = EpistemicStatus.SUPERSEDED.value
            t["superseded_at"] = _now_iso()
            # Phase 7 bi-temporal: stamp system-time expiry. Same value as
            # superseded_at by design — superseded_at is the historical
            # name for "when we invalidated our belief", t_expired is the
            # bi-temporal alias that composes with t_created for clean
            # system-time interval queries.
            t["t_expired"] = _now_iso()
            self._refresh_indexed_fields(t)  # P2.6: status + epistemic_status changed

            return t

        # ── Multi-hop: check inverse predicate contradictions ──
        # If we're adding "A works_at X" and the inverse "employs" is
        # single-cardinality, check if "X employs someone_else" already
        # exists — that's a transitive contradiction.
        inverse_pred = get_inverse(predicate)
        if inverse_pred and is_single_cardinality(inverse_pred) and obj_slug:
            for t in self._triples:
                if t["status"] != "active":
                    continue
                if t["subject"] != obj_slug or t["predicate"] != inverse_pred:
                    continue
                existing_obj = t.get("object")
                if existing_obj == subj_slug:
                    continue  # same fact via inverse, not a contradiction

                _auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
                existing_score = _auth_rank.get(t.get("authority", "inferred"), 0) * t.get("confidence", 0.8)
                new_score = _auth_rank.get(new_authority, 0) * new_confidence

                if new_score >= existing_score:
                    log.info(
                        "Inverse contradiction: %s %s %s conflicts with %s %s %s. "
                        "Superseding old triple #%d.",
                        subj_slug, predicate, obj_slug,
                        obj_slug, inverse_pred, existing_obj, t["id"],
                    )
                    t["status"] = "superseded"
                    t["superseded_by"] = self._peek_triple_id()
                    t["valid_until"] = _now_iso()
                    t["epistemic_status"] = EpistemicStatus.SUPERSEDED.value
                    t["superseded_at"] = _now_iso()
                    t["t_expired"] = _now_iso()  # Phase 7 bi-temporal
                    self._refresh_indexed_fields(t)  # P2.6: status + epistemic_status changed
                    return t

        return None

    @staticmethod
    def _upgrade_epistemic(triple: dict, new_status: str) -> None:
        """Upgrade epistemic status if the new one is stronger.

        Pure mutation: callers MUST call ``self._refresh_indexed_fields(triple)``
        after this if the triple is already in the index, OR call
        ``_upgrade_epistemic_indexed`` (instance method) which does both.
        """
        rank = {
            "retracted": 0, "superseded": 1, "contested": 2,
            "uncertain": 3, "believed": 4, "verified": 5,
        }
        current = triple.get("epistemic_status", "believed")
        if rank.get(new_status, 0) > rank.get(current, 0):
            triple["epistemic_status"] = new_status

    def _refresh_indexed_fields(self, triple: dict | None) -> None:
        """Re-derive set-based indexes for a triple after in-place mutation.

        Looks up the triple's index slot via id_to_idx; silent no-op when
        the triple isn't yet in the index (e.g. _load_graph_data migration
        paths run BEFORE the initial index rebuild). O(1) lookup + O(K)
        refresh where K << 20.

        Call this after EVERY in-place mutation that changes any of:
        ``status``, ``system_layer``, ``prediction_outcome``,
        ``epistemic_status``, ``authority``. Skipping a call leaves the
        affected set-based indexes pointing at stale state — the exact
        class of bug P2.6 closes.
        """
        if not triple:
            return
        tid = triple.get("id")
        if tid is None:
            return
        idx = self._index.id_to_idx.get(tid)
        if idx is None:
            return
        self._index.refresh(idx, triple)

    # ── Querying ──

    def query_entity(
        self,
        entity: str,
        depth: int = 2,
        *,
        predicates=None,
        entity_types=None,
        include_inverse: bool = False,
        exclude_gated: bool = False,
    ) -> dict | None:
        """Query everything known about an entity.

        Returns structured result with entity data, triples grouped by predicate,
        connected entities, and epistemic metadata.

        Three optional filters use the ontology (2026-11-10; before, no read
        consulted it). Without them the answer is what it always was.

        * ``predicates``: only these relationships. Another name of a
          predicate is the predicate.
        * ``entity_types``: only facts whose OTHER end is of one of these
          types or groups (``person``, ``agent``, ``literal``...).
        * ``include_inverse``: a fact stored the other way round counts. Asked
          for ``works_at`` about Acme, a stored "Acme employs Ada" is returned
          as Ada ``works_at`` Acme, marked ``via_inverse: "employs"``. Only
          some inverses are written at insert time, and only in one
          direction; this reads the rest. A derived row is left out when the
          same fact is also stored directly.

        With a filter the result carries ``filters``: what was applied, and
        which names the ontology does not know.

        ``exclude_gated`` leaves out every fact tagged ``source_gated`` (read
        from a folder the contract gates) and counts them in
        ``gated_excluded``. The tag is set whatever the privacy mode was at
        ingest; whether it matters is the CALLER's knowledge: a tool whose
        answer goes to a cloud model passes True (threat-model 9.12).

        Fix #4: Results are filtered by effective_weight (excludes near-zero facts)
        and sorted by weight within each predicate group so the agent sees the
        most reliable facts first.
        """
        slug = self._registry.resolve(entity)
        if not slug:
            return None

        ent = self._registry.entities[slug]
        self._registry.bump_access(slug)

        # Collect triples where this entity is subject or object.
        # Uses the TripleIndex for O(1) candidate selection instead of
        # a full O(n) scan. The index provides the set of active triples
        # matching the slug; we still filter by effective_weight and
        # status inline because those are post-reweight derived values.
        triples_as_subject: dict[str, list[dict]] = {}
        triples_as_object: dict[str, list[dict]] = {}
        # Phase 6D: collect every triple id we touch so we can call
        # bump_co_recall once at the end.
        touched_triple_ids: list[int] = []
        min_qw = _load_memory_policy()["min_query_weight"]
        # World-time gate: a triple whose validity window has closed
        # (``valid_until`` in the past — e.g. the old belief after a
        # temporal succession) is HISTORY, not current truth. query_entity
        # answers "what is true NOW"; serving world-expired facts alongside
        # their successors fed contradictory state into chat context (the
        # stale "pending review" served for 58 days next to reality,
        # 2026-07-14). Point-in-time reads go through query_entity_at.
        _today = _today_iso()

        def _world_expired(t: dict) -> bool:
            vu = t.get("valid_until")
            return bool(vu) and str(vu)[:10] <= _today

        gated_excluded = 0

        # ── Ontology filters (all off by default) ──
        wanted, unknown_predicates = resolve_predicate_filter(predicates)
        allowed_types, unknown_types = resolve_type_filter(entity_types)
        filtered = bool(wanted) or allowed_types is not None
        # stored predicate -> the asked-for predicate it is the inverse of
        inverse_of: dict[str, str] = {}
        if wanted and include_inverse:
            for name in wanted:
                inv = get_inverse(name)
                if inv and inv not in wanted:
                    inverse_of[inv] = name

        def _place(stored: str, entity_is_subject: bool):
            """Where a stored fact goes in the answer: (bucket, predicate,
            via) or None when the filter leaves it out. A fact stored under
            the inverse of an asked-for predicate changes side."""
            direct = triples_as_subject if entity_is_subject else triples_as_object
            if not wanted or stored in wanted:
                return direct, stored, None
            if stored in inverse_of:
                other = triples_as_object if entity_is_subject else triples_as_subject
                return other, inverse_of[stored], stored
            return None

        def _type_ok(other_slug: str | None) -> bool:
            if allowed_types is None:
                return True
            if not other_slug:
                return "literal" in allowed_types
            return self._registry.get_type(other_slug).value in allowed_types

        def _other_end(other_slug: str | None, triple_id, via: str | None) -> dict:
            row = {
                "id": triple_id,
                "slug": other_slug,
                "type": self._registry.get_type(other_slug).value if other_slug else "literal",
            }
            if via:
                row["via_inverse"] = via
            return row

        # Walk indexed subject candidates
        for idx in self._index.active_with_subject(slug):
            t = self._triples[idx]
            if t["status"] not in ("active", "contested"):
                continue
            if _world_expired(t):
                continue
            ew = t.get("effective_weight")
            if ew is not None and ew < min_qw:
                continue
            if exclude_gated and self._fact_gated(t):
                gated_excluded += 1
                continue
            pred = t["predicate"]
            placed = _place(pred, True)
            if placed is None or not _type_ok(t["object"] or None):
                continue
            bucket, pred, via = placed
            obj_display = self._registry.get_name(t["object"]) if t["object"] else t.get("object_literal", "?")
            bucket.setdefault(pred, []).append({
                **_other_end(t["object"] or None, t.get("id"), via),
                "value": obj_display,
                "confidence": t["confidence"],
                "authority": t["authority"],
                "epistemic_status": t.get("epistemic_status", "believed"),
                "knowledge_type": t.get("knowledge_type", "declarative"),
                "source_date": t.get("source_date", ""),
                "effective_weight": ew,
                "source_gated": bool(self._fact_gated(t)),
                "agent_authored": bool(t.get("agent_authored", False)),
            })
            t["last_accessed"] = _now_iso()
            t["access_count"] = t.get("access_count", 0) + 1
            if t.get("id") is not None:
                touched_triple_ids.append(t["id"])

        # Walk indexed object candidates
        for idx in self._index.active_with_object(slug):
            t = self._triples[idx]
            if t["status"] not in ("active", "contested"):
                continue
            if _world_expired(t):
                continue
            ew = t.get("effective_weight")
            if ew is not None and ew < min_qw:
                continue
            if exclude_gated and self._fact_gated(t):
                gated_excluded += 1
                continue
            pred = t["predicate"]
            placed = _place(pred, False)
            if placed is None or not _type_ok(t["subject"]):
                continue
            bucket, pred, via = placed
            subj_display = self._registry.get_name(t["subject"])
            bucket.setdefault(pred, []).append({
                **_other_end(t["subject"], t.get("id"), via),
                "value": subj_display,
                "confidence": t["confidence"],
                "authority": t["authority"],
                "epistemic_status": t.get("epistemic_status", "believed"),
                "knowledge_type": t.get("knowledge_type", "declarative"),
                "source_date": t.get("source_date", ""),
                "effective_weight": ew,
                "source_gated": bool(self._fact_gated(t)),
                "agent_authored": bool(t.get("agent_authored", False)),
            })
            t["last_accessed"] = _now_iso()
            t["access_count"] = t.get("access_count", 0) + 1
            if t.get("id") is not None:
                touched_triple_ids.append(t["id"])

        # A derived row (read through an inverse) is dropped when the same
        # fact is also stored directly: the swap rules write some inverses.
        if inverse_of:
            for bucket in (triples_as_subject, triples_as_object):
                for pred, rows in bucket.items():
                    stored_ends = {(r["slug"], r["value"]) for r in rows if "via_inverse" not in r}
                    bucket[pred] = [
                        r for r in rows
                        if "via_inverse" not in r or (r["slug"], r["value"]) not in stored_ends
                    ]

        # Sort each predicate group by effective_weight descending
        for pred_triples in triples_as_subject.values():
            pred_triples.sort(key=lambda x: x.get("effective_weight") or 0, reverse=True)
        for pred_triples in triples_as_object.values():
            pred_triples.sort(key=lambda x: x.get("effective_weight") or 0, reverse=True)

        # Phase 6D: Hebbian co-recall — strengthen the association between
        # all triples retrieved together in this query response. This is
        # passive observation accumulation; effects show up in future
        # re-ranking once enough data accumulates.
        self.bump_co_recall(touched_triple_ids)

        # Get graph connections (combined graph for broader reach)
        connected = self.get_connected(ent["canonical_name"], depth=depth)
        if exclude_gated:
            # An entity known only through gated facts is not named as a
            # neighbour either.
            hidden_names, _pairs = self._gated_only()
            if ent["canonical_name"] in hidden_names:
                return None
            if hidden_names:
                connected = [c for c in connected if c.get("entity") not in hidden_names]

        return {
            "entity": {
                "slug": slug,
                "name": ent["canonical_name"],
                "type": ent.get("entity_type", "thing"),
                "authority": ent.get("authority", "inferred"),
                "first_seen": ent.get("first_seen", ""),
                "access_count": ent.get("access_count", 0),
            },
            "facts": triples_as_subject,
            "referenced_by": triples_as_object,
            "connected": connected,
            **({
                "filters": {
                    "predicates": wanted,
                    "entity_types": sorted(allowed_types) if allowed_types is not None else [],
                    "include_inverse": bool(include_inverse),
                    "unknown_predicates": unknown_predicates,
                    "unknown_types": unknown_types,
                },
            } if filtered or unknown_predicates or unknown_types else {}),
            **({"gated_excluded": gated_excluded} if exclude_gated else {}),
        }

    def _gated_only(self) -> tuple[set[str], set[frozenset]]:
        """What exists in the graph ONLY because of facts read from a gated
        folder: the names of entities whose every active fact is gated, and
        the pairs of entities connected by gated facts alone. A reader that
        withholds gated facts must also not name these in a neighbourhood or
        walk these in a path, or the answer says the fact exists."""
        gated_names: set[str] = set()
        open_names: set[str] = set()
        gated_pairs: set[frozenset] = set()
        open_pairs: set[frozenset] = set()
        for t in self._triples:
            if not isinstance(t, dict) or t.get("status") != "active":
                continue
            gated = bool(self._fact_gated(t))
            subject = self._registry.get_name(t["subject"])
            obj = self._registry.get_name(t["object"]) if t.get("object") else None
            (gated_names if gated else open_names).add(subject)
            if obj:
                (gated_names if gated else open_names).add(obj)
                (gated_pairs if gated else open_pairs).add(frozenset((subject, obj)))
        return gated_names - open_names, gated_pairs - open_pairs

    def search_entities_ungated(self, query: str) -> list[dict]:
        """``search_entities`` without the entities known only through gated
        facts: for name suggestions in an answer that goes to a cloud model."""
        hidden_names, _pairs = self._gated_only()
        return [m for m in self.search_entities(query) if m.get("entity") not in hidden_names]

    def _served_now(self, t: dict, today: str, min_weight: float) -> bool:
        """Whether a fact is part of "what is true now": active, its validity
        window open, and not decayed below the query floor. The same gate
        :meth:`query_entity` applies."""
        if t.get("status") != "active":
            return False
        valid_until = t.get("valid_until")
        if valid_until and str(valid_until)[:10] <= today:
            return False
        weight = t.get("effective_weight")
        return not (weight is not None and weight < min_weight)

    def find_facts(
        self,
        *,
        predicates=None,
        subject_types=None,
        object_types=None,
        limit: int = 50,
        offset: int = 0,
        exclude_gated: bool = False,
    ) -> dict:
        """Facts across the WHOLE graph by relationship and by the types at
        either end: "every birthday", "who works where", "what does any
        person own". ``query_entity`` starts from one entity; this does not.

        Returns ``{items, total, has_more, filters}``; ``total`` is the true
        count of matching facts, whatever ``limit`` is (Rule 20). At least
        one filter is required: listing every fact is not a question.
        ``exclude_gated``: see :meth:`query_entity`; ``total`` then counts
        the facts that may be shown, and ``gated_excluded`` the rest.
        """
        wanted, unknown_predicates = resolve_predicate_filter(predicates)
        subject_ok, unknown_subject = resolve_type_filter(subject_types)
        object_ok, unknown_object = resolve_type_filter(object_types)
        filters = {
            "predicates": wanted,
            "subject_types": sorted(subject_ok) if subject_ok is not None else [],
            "object_types": sorted(object_ok) if object_ok is not None else [],
            "unknown_predicates": unknown_predicates,
            "unknown_types": [*unknown_subject, *[t for t in unknown_object if t not in unknown_subject]],
        }
        if not wanted and subject_ok is None and object_ok is None:
            return {"items": [], "total": 0, "has_more": False, "filters": filters, "error": "no_filter"}
        wanted_set = set(wanted)
        today = _today_iso()
        min_weight = _load_memory_policy()["min_query_weight"]
        matches: list[dict] = []
        gated_excluded = 0
        for t in self._triples:
            if not isinstance(t, dict) or not self._served_now(t, today, min_weight):
                continue
            if wanted_set and t.get("predicate") not in wanted_set:
                continue
            obj_slug = t.get("object") or None
            subject_type = self._registry.get_type(t["subject"]).value
            object_type = self._registry.get_type(obj_slug).value if obj_slug else "literal"
            if subject_ok is not None and subject_type not in subject_ok:
                continue
            if object_ok is not None and object_type not in object_ok:
                continue
            if exclude_gated and self._fact_gated(t):
                gated_excluded += 1
                continue
            matches.append({
                "id": t.get("id"),
                "subject": self._registry.get_name(t["subject"]),
                "subject_slug": t["subject"],
                "subject_type": subject_type,
                "predicate": t["predicate"],
                "object": self._registry.get_name(obj_slug) if obj_slug else t.get("object_literal", ""),
                "object_slug": obj_slug,
                "object_type": object_type,
                "confidence": t.get("confidence"),
                "authority": t.get("authority"),
                "epistemic_status": t.get("epistemic_status", "believed"),
                "source_date": t.get("source_date", ""),
                "effective_weight": t.get("effective_weight"),
                "source_gated": bool(self._fact_gated(t)),
            })
        matches.sort(key=lambda r: (-(r.get("effective_weight") or 0), r["subject"], r["predicate"], str(r["object"])))
        start = max(0, int(offset))
        size = max(1, int(limit))
        page = matches[start:start + size]
        return {
            "items": page,
            "total": len(matches),
            "has_more": start + len(page) < len(matches),
            "filters": filters,
            **({"gated_excluded": gated_excluded} if exclude_gated else {}),
        }

    def follow_chain(self, entity: str, chain, *, limit: int = 50, exclude_gated: bool = False) -> dict | None:
        """Follow a chain of relationships from an entity: with
        ``["works_at", "located_in"]``, the places of the organizations the
        entity works at. Each step also follows a fact stored under the
        predicate's declared inverse (``employs`` for ``works_at``).

        Returns None when the entity is unknown, else ``{entity, chain,
        paths, total, has_more, truncated, unknown_predicates}``. A path is
        the list of things reached, one per step; only paths that complete
        every step are returned. A plain value can only end a chain.
        ``exclude_gated``: see :meth:`query_entity`; a gated fact is not
        followed, so nothing reached only through one is returned.
        """
        slug = self._registry.resolve(entity)
        if not slug:
            return None
        steps, unknown = resolve_predicate_filter(chain)
        ordered: list[str] = []
        for raw in chain or []:
            (canonical, _unknown) = resolve_predicate_filter([raw])
            if canonical:
                ordered.append(canonical[0])
        result = {
            "entity": {"slug": slug, "name": self._registry.get_name(slug), "type": self._registry.get_type(slug).value},
            "chain": ordered,
            "paths": [],
            "total": 0,
            "has_more": False,
            "truncated": False,
            "unknown_predicates": unknown,
        }
        if not ordered:
            result["error"] = "no_chain"
            return result
        if len(ordered) > _MAX_CHAIN_STEPS:
            result["error"] = "chain_too_long"
            result["max_steps"] = _MAX_CHAIN_STEPS
            return result

        today = _today_iso()
        min_weight = _load_memory_policy()["min_query_weight"]

        def node(other: str | None, t: dict) -> dict:
            gated = bool(self._fact_gated(t))
            if other:
                return {"slug": other, "name": self._registry.get_name(other), "type": self._registry.get_type(other).value, "source_gated": gated}
            return {"slug": None, "name": t.get("object_literal", ""), "type": "literal", "source_gated": gated}

        gated_excluded = 0

        def usable(t: dict, wanted: str) -> bool:
            nonlocal gated_excluded
            if t.get("predicate") != wanted or not self._served_now(t, today, min_weight):
                return False
            if exclude_gated and self._fact_gated(t):
                gated_excluded += 1
                return False
            return True

        frontier: list[tuple[str | None, list[dict]]] = [(slug, [])]
        truncated = False
        for step, predicate in enumerate(ordered):
            inverse = get_inverse(predicate)
            last = step == len(ordered) - 1
            reached: list[tuple[str | None, list[dict]]] = []
            for current, path in frontier:
                if not current:
                    continue  # a plain value has no facts of its own
                seen: set = set()
                for idx in self._index.active_with_subject(current):
                    t = self._triples[idx]
                    if not usable(t, predicate):
                        continue
                    other = t.get("object") or None
                    if not other and not last:
                        continue
                    key = other or ("literal", t.get("object_literal"))
                    if key in seen:
                        continue
                    seen.add(key)
                    reached.append((other, [*path, {**node(other, t), "predicate": predicate}]))
                if inverse:
                    for idx in self._index.active_with_object(current):
                        t = self._triples[idx]
                        if not usable(t, inverse):
                            continue
                        other = t["subject"]
                        if other in seen:
                            continue
                        seen.add(other)
                        reached.append((other, [*path, {**node(other, t), "predicate": predicate, "via_inverse": inverse}]))
            if len(reached) > _MAX_CHAIN_FRONTIER:
                reached = reached[:_MAX_CHAIN_FRONTIER]
                truncated = True
            frontier = reached
            if not frontier:
                break

        paths = [path for _end, path in frontier if len(path) == len(ordered)]
        size = max(1, int(limit))
        result["paths"] = paths[:size]
        result["total"] = len(paths)
        result["has_more"] = len(paths) > size
        result["truncated"] = truncated
        if exclude_gated:
            result["gated_excluded"] = gated_excluded
        return result

    def query_path(self, entity_a: str, entity_b: str, *, exclude_gated: bool = False) -> list[dict] | None:
        """Find shortest path between two entities using SPO graph only.

        Unlike the old implementation, this uses the directed SPO graph,
        so paths are semantically meaningful (not just co-mentions).
        Falls back to combined graph if no SPO path exists.
        """
        slug_a = self._registry.resolve(entity_a)
        slug_b = self._registry.resolve(entity_b)
        if not slug_a or not slug_b:
            return None

        name_a = self._registry.get_name(slug_a)
        name_b = self._registry.get_name(slug_b)

        # A connection that exists only through gated facts is not walked:
        # naming the hop would say the fact exists.
        skip_edge = None
        if exclude_gated:
            hidden_names, hidden_pairs = self._gated_only()
            if name_a in hidden_names or name_b in hidden_names:
                return None
            if hidden_pairs:
                def skip_edge(u: str, v: str) -> bool:
                    return frozenset((u, v)) in hidden_pairs

        # Try SPO graph first (semantically meaningful paths)
        path = None
        try:
            # Treat as undirected for path finding (relationships work both ways)
            path = nx.shortest_path(self._spo_graph.to_undirected(), name_a, name_b, skip_edge=skip_edge)
        except (nx.NetworkXError, nx.NodeNotFound):
            pass

        # Fallback to combined graph
        if not path:
            try:
                path = nx.shortest_path(self._graph, name_a, name_b, skip_edge=skip_edge)
            except (nx.NetworkXError, nx.NodeNotFound):
                return None

        # Build path with supporting triples
        result = []
        for i in range(len(path) - 1):
            from_node = path[i]
            to_node = path[i + 1]

            from_slug = self._registry.resolve(from_node)
            to_slug = self._registry.resolve(to_node)
            supporting = []
            if from_slug and to_slug:
                for t in self._triples:
                    if t["status"] != "active":
                        continue
                    if exclude_gated and self._fact_gated(t):
                        continue  # the hop is named; the gated fact behind it is not
                    if ((t["subject"] == from_slug and t.get("object") == to_slug)
                            or (t["subject"] == to_slug and t.get("object") == from_slug)):
                        supporting.append({
                            "predicate": t["predicate"],
                            "confidence": t["confidence"],
                            "authority": t["authority"],
                            "epistemic_status": t.get("epistemic_status", "believed"),
                        })

            # Determine edge type
            edge_data = {}
            if self._spo_graph.has_edge(from_node, to_node):
                edge_data = dict(self._spo_graph[from_node][to_node])
            elif self._spo_graph.has_edge(to_node, from_node):
                edge_data = dict(self._spo_graph[to_node][from_node])
            elif self._graph.has_edge(from_node, to_node):
                edge_data = dict(self._graph[from_node][to_node])

            relations = edge_data.get("relations", [edge_data.get("relation", "connected")])

            result.append({
                "from": from_node,
                "to": to_node,
                "relations": relations,
                "triples": supporting,
                "semantic": bool(supporting),  # True if backed by SPO triples
            })

        return result

    def get_contradictions(self) -> list[dict]:
        """Find all contradictions in the graph.

        Returns pairs of triples that conflict (same subject + single-cardinality
        predicate, different objects, both active/contested).

        TTL-cached (P1.5) + invalidated on every mutation.
        """
        return self._read_with_cache(
            cache_attr="_contradictions_cache",
            at_attr="_contradictions_cache_at",
            lock=self._contradictions_cache_lock,
            compute=self._compute_contradictions,
        )

    def _compute_contradictions(self) -> list[dict]:
        """Compute contradictions list. Pure read — no caching, no mutation."""
        contradictions = []
        seen = set()

        for t in self._triples:
            if t["status"] not in ("active", "contested"):
                continue
            if not is_single_cardinality(t["predicate"]):
                continue

            key = (t["subject"], t["predicate"])
            if key in seen:
                continue

            # Find all active triples with same subject+predicate
            matching = [
                other for other in self._triples
                if other["status"] in ("active", "contested")
                and other["subject"] == t["subject"]
                and other["predicate"] == t["predicate"]
                and other["id"] != t["id"]
            ]

            if matching:
                seen.add(key)
                subj_name = self._registry.get_name(t["subject"])
                for other in matching:
                    contradictions.append({
                        "subject": subj_name,
                        "predicate": t["predicate"],
                        "triple_a": {
                            "id": t["id"],
                            "object": self._registry.get_name(t.get("object")) or t.get("object_literal"),
                            "authority": t["authority"],
                            "confidence": t["confidence"],
                            "source_date": t.get("source_date"),
                        },
                        "triple_b": {
                            "id": other["id"],
                            "object": self._registry.get_name(other.get("object")) or other.get("object_literal"),
                            "authority": other["authority"],
                            "confidence": other["confidence"],
                            "source_date": other.get("source_date"),
                        },
                    })

        return contradictions

    # ── LLM triple extraction ──

    # Tool-calling schema for structured triple extraction.
    # Using function calling instead of free-form JSON eliminates parsing
    # failures from code fences, preamble text, and malformed JSON.
    _TRIPLE_EXTRACT_TOOL = {
        "name": "record_triples",
        "description": "Record structured knowledge triples extracted from text.",
        "input_schema": {
            "type": "object",
            "properties": {
                "triples": {
                    "type": "array",
                    "maxItems": 30,
                    "items": {
                        "type": "object",
                        "properties": {
                            "subject": {"type": "string", "description": "Full entity name (proper noun, not a pronoun or generic word)"},
                            "subject_type": {"type": "string", "enum": _SUBJECT_TYPE_CHOICES},
                            "predicate": {"type": "string", "description": "Relationship type from the ontology"},
                            "object": {"type": "string", "description": "Full entity name or attribute value"},
                            "object_type": {"type": "string", "enum": _OBJECT_TYPE_CHOICES},
                            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                            "knowledge_type": {"type": "string", "enum": ["declarative", "episodic", "procedural", "normative", "intentional"]},
                        },
                        "required": ["subject", "subject_type", "predicate", "object", "object_type", "confidence", "knowledge_type"],
                    },
                },
            },
            "required": ["triples"],
        },
    }

    # P2 structured outputs (2026-06-11) — API-enforced output schema for
    # the FREE-FORM fallback path (_extract_via_freeform). This is the
    # sanitized twin of _TRIPLE_EXTRACT_TOOL["input_schema"]: same
    # {"triples": [...]} envelope, same per-item fields and enums, minus
    # the schema keywords the structured-outputs API rejects (maxItems,
    # minimum/maximum — stripped; the parser's triples_data[:30] slice and
    # float() coercion enforce those bounds downstream), plus
    # additionalProperties:false on every object node (API requirement).
    # The twin relationship is LOCKED by test: _sanitize_json_schema(tool
    # input_schema) must equal this constant exactly, so drift in either
    # contract fails loudly. See
    # tests/unit/memory/test_triple_extract_structured_outputs.py.
    _TRIPLE_EXTRACT_OUTPUT_SCHEMA = {
        "type": "object",
        "properties": {
            "triples": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "subject": {"type": "string", "description": "Full entity name (proper noun, not a pronoun or generic word)"},
                        "subject_type": {"type": "string", "enum": _SUBJECT_TYPE_CHOICES},
                        "predicate": {"type": "string", "description": "Relationship type from the ontology"},
                        "object": {"type": "string", "description": "Full entity name or attribute value"},
                        "object_type": {"type": "string", "enum": _OBJECT_TYPE_CHOICES},
                        "confidence": {"type": "number"},
                        "knowledge_type": {"type": "string", "enum": ["declarative", "episodic", "procedural", "normative", "intentional"]},
                    },
                    "required": ["subject", "subject_type", "predicate", "object", "object_type", "confidence", "knowledge_type"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["triples"],
        "additionalProperties": False,
    }

    # P2.3 (2026-05-12) — multi-document batch extraction tool. Identical
    # shape to _TRIPLE_EXTRACT_TOOL plus a `source_doc` attribution field
    # per triple so the caller can route extracted facts back to the
    # originating document. Kept as a SIBLING schema (not an extension)
    # so the single-source path stays byte-identical to its prior shape.
    _TRIPLE_EXTRACT_BATCH_TOOL = {
        "name": "record_triples_batch",
        "description": (
            "Record structured knowledge triples extracted from MULTIPLE "
            "source documents. Each triple MUST carry source_doc set to "
            "the doc id of the document it came from."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "triples": {
                    "type": "array",
                    "maxItems": 200,
                    "items": {
                        "type": "object",
                        "properties": {
                            "source_doc": {"type": "string", "description": "Doc id like 'doc1', 'doc2' matching the [DOC:id] marker the fact came from"},
                            "subject": {"type": "string", "description": "Full entity name (proper noun, not a pronoun or generic word)"},
                            "subject_type": {"type": "string", "enum": _SUBJECT_TYPE_CHOICES},
                            "predicate": {"type": "string", "description": "Relationship type from the ontology"},
                            "object": {"type": "string", "description": "Full entity name or attribute value"},
                            "object_type": {"type": "string", "enum": _OBJECT_TYPE_CHOICES},
                            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                            "knowledge_type": {"type": "string", "enum": ["declarative", "episodic", "procedural", "normative", "intentional"]},
                        },
                        "required": ["source_doc", "subject", "subject_type", "predicate", "object", "object_type", "confidence", "knowledge_type"],
                    },
                },
            },
            "required": ["triples"],
        },
    }

    async def _extract_via_tool_call(
        self, text: str, vocab: str, source_file: str,
    ) -> list[dict] | None:
        """Extract triples using structured tool calling (preferred path).

        Returns a list of triple dicts on success, or None if tool calling
        is unavailable or fails (caller should fall back to freeform).
        """
        if not self._llm or not hasattr(self._llm, "complete_with_tools"):
            return None

        from agntspace.llm.base import Message

        system = (
            "Extract structured knowledge triples from the user's text.\n"
            f"{vocab}\n"
            "Rules:\n"
            "- Only extract facts explicitly stated in the text\n"
            "- Use full proper names, never pronouns or generic words\n"
            "- Prefer specific predicates from the ontology over 'related_to'\n"
            "- Do NOT extract internal system/pipeline terminology (status "
            "flags, transaction-type buckets, ingest/processing verbs, pipeline "
            "stage names) as entities or concepts — they are process artifacts, "
            "not facts about the user's world, even when the text discusses them\n"
            "- Max 30 triples\n"
            "Call the record_triples tool with your extractions."
        )

        try:
            response = await self._llm.complete_with_tools(
                messages=[Message(role="user", content=text)],
                tools=[self._TRIPLE_EXTRACT_TOOL],
                system=system,
                max_tokens=2048,
                temperature=0.1,
            )
        except Exception as e:
            log.debug("Tool-call extraction failed, will fall back: %s", e)
            return None

        # Parse the tool call result
        if not response.tool_calls:
            return None

        for tc in response.tool_calls:
            if tc.name == "record_triples":
                triples = tc.input.get("triples", [])
                if isinstance(triples, list):
                    return triples
        return None

    async def _extract_via_freeform(
        self, text: str, vocab: str, source_file: str,
    ) -> list[dict] | None:
        """Extract triples via free-form JSON (fallback path).

        Used when tool calling is unavailable (agent path) or fails.

        P2 structured outputs (2026-06-11): both branches pass
        ``response_schema=_TRIPLE_EXTRACT_OUTPUT_SCHEMA`` so structured-
        output-capable cloud models return API-ENFORCED JSON in the
        ``{"triples": [...]}`` envelope — the SAME envelope the tool-call
        path's record_triples contract already uses. The instruction text
        still asks for a bare array: that is the optimal shape for
        UNENFORCED targets (local Ollama models, kill-switch off, legacy
        providers), and when enforcement IS active the API grammar
        overrides the instruction anyway. The parser below accepts BOTH
        shapes symmetrically (dream slice-2 precedent: every parse path
        consuming a newly-enforced shape must handle it AND the legacy
        shape). Rollback: ``structured_outputs.enabled: false`` in
        models.yaml — the provider-level kill switch degrades every site,
        including this one, to the legacy parse-only path; no per-site
        knob because triple extraction has no config surface of its own.
        TypeError fallback keeps legacy/stub agents and providers without
        the kwarg working unchanged (established P2 convention).
        """
        task_instruction = (
            "Extract structured knowledge triples from the text below as a JSON array.\n"
            "Each triple: {subject, subject_type, predicate, object, object_type, confidence, knowledge_type}.\n"
            f"{vocab}\n"
            "Rules: only facts present in text, prefer specific predicates, full entity names, max 30 triples.\n"
            "Return ONLY the JSON array, no other text."
        )

        try:
            if self._agent:
                # Triple extraction is multi-field structured output (subject,
                # predicate, object, types, confidence, knowledge_type) with
                # closed predicate vocabulary. Same class of discrimination
                # work as compile_wiki — small models default to (X,
                # related_to, None) instead of picking real predicates. Use
                # capable; in local mode this maps to qwen2.5:14b (decent),
                # in cloud mode it routes around the hybrid fast-tier list.
                try:
                    raw_response = await self._agent.process_task(
                        task=task_instruction, context=text, model_tier="capable",
                        response_schema=self._TRIPLE_EXTRACT_OUTPUT_SCHEMA,
                    )
                except TypeError:
                    # Legacy/stub agent without the response_schema kwarg.
                    raw_response = await self._agent.process_task(
                        task=task_instruction, context=text, model_tier="capable",
                    )
            elif self._llm:
                from agntspace.llm.base import Message
                try:
                    response = await self._llm.complete(
                        messages=[Message(role="user", content=text)],
                        system=_build_triple_extract_prompt(),
                        max_tokens=2048,
                        temperature=0.2,
                        response_schema=self._TRIPLE_EXTRACT_OUTPUT_SCHEMA,
                    )
                except TypeError:
                    # Legacy/stub provider without the response_schema kwarg.
                    response = await self._llm.complete(
                        messages=[Message(role="user", content=text)],
                        system=_build_triple_extract_prompt(),
                        max_tokens=2048,
                        temperature=0.2,
                    )
                raw_response = response.content
            else:
                return None
        except Exception as e:
            log.warning("Triple extraction failed: %s", e)
            return None

        raw = raw_response.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:])
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()

        try:
            triples_data = json.loads(raw)
        except json.JSONDecodeError:
            log.warning("Failed to parse triple extraction JSON")
            self._extraction_metrics["failed_extractions"] += 1
            return None

        # P2 envelope unwrap: enforced structured output produces
        # {"triples": [...]}; legacy unenforced output is a bare array.
        # Accept both. A dict without "triples" (or with a non-list value)
        # falls through to the isinstance check below and fails as before.
        if isinstance(triples_data, dict):
            triples_data = triples_data.get("triples")

        if not isinstance(triples_data, list):
            self._extraction_metrics["failed_extractions"] += 1
            return None

        return triples_data

    async def extract_triples_llm(
        self,
        text: str,
        source_file: str = "",
        source_date: str = "",
        authority: str = "system",
        max_triples: int = 30,
        confidence: float | None = None,
    ) -> list[dict]:
        """Extract structured triples from text via the main agent.

        Markdown structure (headers, bullets, code fences, frontmatter, HTML)
        is stripped before the text reaches the LLM, so structural scaffolding
        (section labels like "## User Journal") cannot be mistaken for
        entities. This invariant is language-agnostic and enforced centrally.

        This method is the WRITER — it calls :meth:`add_triple` for every valid
        triple and returns the ``created`` list of ``{"id": triple_id, **triple}``
        (rejected triples, ``id < 0``, are excluded, so ``len(created)`` is an
        honest count — Rule 20). Callers must consume those ids, NOT re-add.

        ``max_triples`` bounds the write at the boundary (default 30 = the prior
        hardcoded cap; existing callers are unchanged). ``confidence`` overrides
        the per-triple LLM confidence with a uniform value when set — the
        research path passes its configured ``default_confidence``; every other
        caller leaves it ``None`` and keeps per-triple confidence.
        """
        if not self._agent and not self._llm:
            return []

        from agntspace.text import strip_markdown_structure

        text = strip_markdown_structure(text)
        if not text.strip():
            return []

        vocab = build_extraction_prompt()

        triples_data = await self._extract_via_tool_call(text, vocab, source_file)
        if triples_data is None:
            # Fallback: free-form JSON (agent path or tool-call failure)
            triples_data = await self._extract_via_freeform(text, vocab, source_file)
        if triples_data is None:
            return []

        self._extraction_metrics["total_extractions"] += 1

        if not triples_data and len(text) > 100:
            self._extraction_metrics["empty_extractions"] += 1

        # Fix #7 (hardened): Validate extracted entities actually appear in source text.
        # Rule #16: NO FABRICATED DATA — EVER.
        # Original check only skipped triples where BOTH entities were missing.
        # Hardened check: require BOTH entities present in source text.
        # A triple like (Real Entity, invented_relationship, Fabricated Entity)
        # is still a fabrication even though one entity matches.
        text_lower = text.lower()

        created = []
        for t in triples_data[:max_triples]:
            try:
                subj = t["subject"]
                obj = t["object"]

                # Check if entities are hallucinated (not present in source)
                subj_in_text = subj.lower() in text_lower
                obj_in_text = obj.lower() in text_lower

                if not subj_in_text and not obj_in_text:
                    # BOTH entities missing — clearly hallucinated
                    self._extraction_metrics["hallucinated_entities"] += 1
                    log.debug(
                        "Skipping hallucinated triple (both absent): '%s' and '%s' not in source text",
                        subj, obj,
                    )
                    continue

                if not subj_in_text or not obj_in_text:
                    # ONE entity missing — likely partial hallucination.
                    # Only allow if the missing entity is a short common word
                    # (e.g., predicate objects like "active", "completed")
                    # or if it's a known entity in the registry.
                    missing = subj if not subj_in_text else obj
                    # Allow single-word status/attribute values (common in triples)
                    if " " not in missing.strip() and len(missing) < 20:
                        pass  # Single words are often attribute values, allow
                    else:
                        # Multi-word name not in source — likely fabricated
                        # Check registry as fallback (it might be a known entity)
                        known_entity = False
                        if hasattr(self, "_registry") and self._registry:
                            try:
                                resolved = self._registry.resolve(missing)
                                known_entity = resolved is not None
                            except Exception:
                                pass
                        if not known_entity:
                            self._extraction_metrics["hallucinated_entities"] += 1
                            log.debug(
                                "Skipping partially hallucinated triple: '%s' not in source text and not a known entity",
                                missing,
                            )
                            continue

                triple_id = self.add_triple(
                    subject=subj,
                    predicate=t["predicate"],
                    obj=obj,
                    authority=authority,
                    source_file=source_file,
                    source_date=source_date or _today_iso(),
                    confidence=confidence if confidence is not None else float(t.get("confidence", 0.8)),
                    subject_type=t.get("subject_type", "concept"),
                    object_type=t.get("object_type", "concept"),
                    knowledge_type=t.get("knowledge_type"),
                    # RC3 — same source-path derivation as the batch path, so
                    # the two extractors cannot disagree about provenance.
                    agent_authored=is_agent_authored_source(source_file),
                )
                if triple_id < 0:
                    # add_triple's write gate rejected this triple (junk name,
                    # pipeline-vocab artifact, self-loop, coerced-away literal,
                    # or ontology failure). Do NOT report it as created —
                    # otherwise the returned list, total_triples_extracted, and
                    # the "N triples extracted" activity count all overstate the
                    # real write (Rule 20). Mirrors the batch path's guard.
                    continue
                created.append({"id": triple_id, **t})

                # Track predicate and knowledge type distribution
                pred = t["predicate"]
                self._extraction_metrics["predicate_distribution"][pred] = \
                    self._extraction_metrics["predicate_distribution"].get(pred, 0) + 1
                kt = t.get("knowledge_type", "declarative")
                self._extraction_metrics["knowledge_type_distribution"][kt] = \
                    self._extraction_metrics["knowledge_type_distribution"].get(kt, 0) + 1

            except (KeyError, TypeError) as e:
                log.debug("Skipping malformed triple: %s", e)
                continue

        self._extraction_metrics["total_triples_extracted"] += len(created)

        if created:
            self.save()
            log.info("Extracted %d triples from %s", len(created), source_file or "text")
            if hasattr(self, "_activity") and self._activity:
                try:
                    subjects = list({t["subject"] for t in created})[:5]
                    self._activity.log("knowledge", "extracted",
                                       f"{len(created)} triples from {source_file or 'conversation'}",
                                       {"count": len(created), "subjects": subjects,
                                        "source": source_file or "conversation"},
                                       importance="medium" if len(created) >= 3 else "low")
                except Exception:
                    pass

        return created

    async def batch_extract_triples_llm(
        self,
        sources: list[dict],
        *,
        authority: str = "system",
    ) -> dict[str, list[dict]]:
        """P2.3 — extract triples from N sources in ONE LLM call (preferred)
        with per-source attribution, falling back to per-source extraction
        on batch failure.

        Args:
            sources: List of dicts each with keys ``text``, ``source_file``,
                and ``source_date``. Empty / missing keys are tolerated:
                a source with empty ``text`` is silently skipped; missing
                ``source_date`` defaults to today; missing ``source_file``
                drops the source entirely (no attribution target).
            authority: Authority label for emitted triples (system / explicit
                / inferred). Same semantics as ``extract_triples_llm``.

        Returns:
            Dict mapping ``source_file`` to the list of created triple dicts
            for THAT source. Sources with zero triples extracted appear as
            empty lists (caller can distinguish "no triples" from "wasn't
            in input"). Empty input returns ``{}``.

        Architectural cuts:
            - Single LLM call concatenates all source texts with explicit
              ``[DOC:id] / [/DOC:id]`` delimiters. Tool schema is
              ``_TRIPLE_EXTRACT_BATCH_TOOL`` — sibling of the single-source
              schema with a required ``source_doc`` field. The LLM is
              instructed to never mix entities across docs and to attribute
              each triple to its origin doc id.
            - Each emitted triple's ``source_doc`` is mapped back to the
              originating source's ``source_file`` + ``source_date`` so
              temporal queries + provenance work correctly post-extraction.
            - Hallucination guard mirrors single-source path: both entities
              must appear in the source text OR the missing one is a short
              attribute value OR registered in the entity registry.
            - **Conservative fallback**: any failure mode (LLM unavailable,
              tool-call returns empty, parse error) falls back to N
              individual ``extract_triples_llm`` calls. No source is
              silently dropped. Per-source path is the legacy contract.

        Honest impact: when N ≥ 5 (catch-up backfill / dream-cycle batch),
        ONE batch call replaces N sequential calls. Saves ~30-60s × (N-1)
        on cloud; more on local. Quality parity with single-source path
        because the multi-doc prompt forces explicit per-doc attribution
        and keeps the same fabrication guard.
        """
        if not sources:
            return {}

        # Try the multi-doc batch path first.
        batch_result = await self._extract_batch_via_tool_call(sources, authority)
        if batch_result is not None:
            return batch_result

        # Conservative fallback: per-source extraction. Preserves the
        # contract that no source is silently dropped if the batch fails.
        log.info(
            "batch_extract_triples_llm: batch path unavailable; falling back "
            "to per-source extraction for %d sources",
            len(sources),
        )
        out: dict[str, list[dict]] = {}
        for src in sources:
            sf = src.get("source_file", "")
            if not sf:
                continue
            text = src.get("text", "")
            if not text:
                out[sf] = []
                continue
            try:
                triples = await self.extract_triples_llm(
                    text,
                    source_file=sf,
                    source_date=src.get("source_date", ""),
                    authority=authority,
                )
                out[sf] = triples
            except Exception:
                log.debug(
                    "Per-source fallback failed for %s",
                    sf, exc_info=True,
                )
                out[sf] = []
        return out

    async def _extract_batch_via_tool_call(
        self,
        sources: list[dict],
        authority: str,
    ) -> dict[str, list[dict]] | None:
        """Internal: single-LLM-call multi-document extraction with
        ``source_doc`` attribution. Returns dict[source_file -> triples]
        on success or None to signal "use the per-source fallback".

        None signals failure (caller falls back); empty-dict-with-keys
        signals "the LLM ran but returned no triples for any source"
        (legitimate result, no fallback needed).
        """
        if not self._llm or not hasattr(self._llm, "complete_with_tools"):
            return None

        from agntspace.llm.base import Message
        from agntspace.text import strip_markdown_structure

        # Build doc-id ↔ source map. Skip sources missing source_file
        # (no attribution target) or with empty text after stripping.
        id_to_source: dict[str, dict] = {}
        prompt_parts: list[str] = []
        for i, src in enumerate(sources, start=1):
            sf = src.get("source_file", "")
            if not sf:
                continue
            text = src.get("text", "")
            stripped = strip_markdown_structure(text)
            if not stripped.strip():
                continue
            doc_id = f"doc{i}"
            id_to_source[doc_id] = src
            # [DOC:id] / [/DOC:id] markers are plain-text delimiters that
            # survive strip_markdown_structure (which targets headers,
            # bullets, code fences) so the LLM sees them intact.
            prompt_parts.append(f"[DOC:{doc_id}]\n{stripped}\n[/DOC:{doc_id}]")

        if not id_to_source or not prompt_parts:
            return None

        combined_text = "\n\n".join(prompt_parts)
        vocab = build_extraction_prompt()

        system = (
            "Extract structured knowledge triples from MULTIPLE source documents.\n"
            "Each document is enclosed by [DOC:id] / [/DOC:id] markers.\n"
            f"{vocab}\n"
            "Rules:\n"
            "- Only extract facts explicitly stated in the text\n"
            "- Use full proper names, never pronouns or generic words\n"
            "- Prefer specific predicates from the ontology over 'related_to'\n"
            "- Do NOT extract internal system/pipeline terminology (status "
            "flags, transaction-type buckets, ingest/processing verbs, pipeline "
            "stage names) as entities or concepts — they are process artifacts, "
            "not facts about the user's world, even when the text discusses them\n"
            "- For EACH triple, set source_doc to the EXACT doc id "
            "(e.g. 'doc1') of the document the fact came from. "
            "NEVER mix entities across documents.\n"
            "- Max 30 triples per document, 200 total\n"
            "Call the record_triples_batch tool with your extractions."
        )

        try:
            response = await self._llm.complete_with_tools(
                messages=[Message(role="user", content=combined_text)],
                tools=[self._TRIPLE_EXTRACT_BATCH_TOOL],
                system=system,
                max_tokens=4096,
                temperature=0.1,
            )
        except Exception as e:
            from agntspace.llm.base import is_terminal_provider_rejection

            if is_terminal_provider_rejection(e):
                # None would fan this out into one call per source. The
                # rejection will not change between them.
                log.warning(
                    "Batch tool-call extraction rejected: %s",
                    getattr(e, "reason", e),
                )
                return {
                    src.get("source_file", ""): []
                    for src in id_to_source.values()
                    if src.get("source_file")
                }
            log.debug("Batch tool-call extraction failed: %s", e)
            return None

        if not response.tool_calls:
            return None

        raw_triples: list[dict] = []
        for tc in response.tool_calls:
            if tc.name == "record_triples_batch":
                payload = tc.input.get("triples", [])
                if isinstance(payload, list):
                    raw_triples = payload
                    break

        # Pre-build the result skeleton — sources with zero extracted triples
        # still appear as empty lists so callers can distinguish "no triples
        # from this source" from "this source wasn't in the input".
        out: dict[str, list[dict]] = {
            src.get("source_file", ""): []
            for src in id_to_source.values()
        }

        if not raw_triples:
            # Legitimate empty result — LLM ran but produced no facts.
            # Returning the empty-but-keyed dict (NOT None) signals success
            # to the caller so the per-source fallback doesn't fire.
            self._extraction_metrics["total_extractions"] += 1
            self._extraction_metrics["empty_extractions"] += 1
            return out

        for t in raw_triples[:200]:
            try:
                doc_id = t.get("source_doc")
                if doc_id not in id_to_source:
                    # LLM invented a doc id that doesn't match any input.
                    # Drop quietly — counted as a hallucinated triple.
                    self._extraction_metrics["hallucinated_entities"] += 1
                    continue

                src = id_to_source[doc_id]
                source_file = src.get("source_file", "")
                source_date = src.get("source_date", "")
                source_text_lower = src.get("text", "").lower()

                subj = t.get("subject", "")
                obj = t.get("object", "")
                if not subj or not obj:
                    continue

                # Hallucination guard — same shape as single-source path:
                # both entities must appear in THIS source's text (not
                # cross-doc), OR the missing one is a short attribute
                # value OR a registered entity.
                subj_in = subj.lower() in source_text_lower
                obj_in = obj.lower() in source_text_lower

                if not subj_in and not obj_in:
                    self._extraction_metrics["hallucinated_entities"] += 1
                    continue

                if not subj_in or not obj_in:
                    missing = subj if not subj_in else obj
                    if " " in missing.strip() or len(missing) >= 20:
                        known_entity = False
                        if hasattr(self, "_registry") and self._registry:
                            try:
                                known_entity = self._registry.resolve(missing) is not None
                            except Exception:
                                pass
                        if not known_entity:
                            self._extraction_metrics["hallucinated_entities"] += 1
                            continue

                triple_id = self.add_triple(
                    subject=subj,
                    predicate=t.get("predicate", "related_to"),
                    obj=obj,
                    authority=authority,
                    source_file=source_file,
                    source_date=source_date or _today_iso(),
                    confidence=float(t.get("confidence", 0.8)),
                    subject_type=t.get("subject_type", "concept"),
                    object_type=t.get("object_type", "concept"),
                    knowledge_type=t.get("knowledge_type"),
                    # RC3: derived from the SOURCE PATH, not from the caller's
                    # intent — the EOD batch consumer cannot forget to pass it,
                    # and any future caller feeding agent-authored prose gets
                    # the tag for free.
                    agent_authored=is_agent_authored_source(source_file),
                )
                if triple_id < 0:
                    # add_triple's quality gate rejected — junk entity name,
                    # self-loop, or ontology validation failure. Drop quietly.
                    continue

                out[source_file].append({"id": triple_id, **t})

                # Track distributions (mirrors single-source path).
                pred = t.get("predicate", "related_to")
                self._extraction_metrics["predicate_distribution"][pred] = \
                    self._extraction_metrics["predicate_distribution"].get(pred, 0) + 1
                kt = t.get("knowledge_type", "declarative")
                self._extraction_metrics["knowledge_type_distribution"][kt] = \
                    self._extraction_metrics["knowledge_type_distribution"].get(kt, 0) + 1

            except (KeyError, TypeError) as e:
                log.debug("Skipping malformed batch triple: %s", e)
                continue

        total_created = sum(len(v) for v in out.values())
        self._extraction_metrics["total_extractions"] += 1
        self._extraction_metrics["total_triples_extracted"] += total_created

        if total_created > 0:
            self.save()
            log.info(
                "Batch extraction: %d triples from %d sources",
                total_created, len(id_to_source),
            )
            if hasattr(self, "_activity") and self._activity:
                try:
                    self._activity.log(
                        "knowledge", "extracted_batch",
                        f"{total_created} triples from {len(id_to_source)} sources",
                        {
                            "total_triples": total_created,
                            "source_count": len(id_to_source),
                            "per_source": {sf: len(triples) for sf, triples in out.items()},
                        },
                        importance="medium" if total_created >= 3 else "low",
                    )
                except Exception:
                    pass

        return out

    def get_extraction_metrics(self) -> dict[str, Any]:
        """Return LLM extraction quality metrics (Fix #7).

        Useful for detecting systematic extraction failures:
        - High failed_extractions: LLM returning bad JSON
        - High empty_extractions: LLM missing facts
        - High hallucinated_entities: LLM inventing entities
        - Skewed predicate_distribution: missing relationship types
        """
        m = dict(self._extraction_metrics)
        total = m["total_extractions"]
        if total > 0:
            m["failure_rate"] = m["failed_extractions"] / total
            m["empty_rate"] = m["empty_extractions"] / total
            m["avg_triples_per_extraction"] = m["total_triples_extracted"] / total
        return m

    # ── Authority + Decay ──

    def upgrade_authority(self, source_file: str, new_authority: str) -> int:
        """Upgrade authority on all triples from a given source.

        Called when user approves pending memory — triples become explicit.
        """
        count = 0
        auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
        new_rank = auth_rank.get(new_authority, 0)

        for t in self._triples:
            if source_file in t.get("source_files", []):
                if auth_rank.get(t.get("authority", "inferred"), 0) < new_rank:
                    t["authority"] = new_authority
                    # User approval = verification event (strongest epistemic act)
                    if new_authority == "explicit":
                        t["epistemic_status"] = EpistemicStatus.VERIFIED.value
                        t["last_verified"] = _now_iso()
                    self._refresh_indexed_fields(t)  # P2.6: authority + maybe epistemic_status changed
                    count += 1

        # Upgrade entities too
        for t in self._triples:
            if source_file in t.get("source_files", []):
                for slug in [t["subject"], t.get("object")]:
                    if slug:
                        self._registry.upgrade_authority(slug, new_authority)
                        if new_authority == "explicit":
                            self._registry.mark_verified(slug)

        if count:
            self._dirty = True
            self.save()
            log.info("Upgraded %d triples to authority=%s from %s", count, new_authority, source_file)

        return count

    def merge_entities(self, slug_keep: str, slug_remove: str) -> dict:
        """Merge two entities AND repoint all triple references (Fix #8).

        Previously entity_registry.merge() deleted the old slug but left triples
        still pointing at it, creating orphaned references that returned '?' on query.

        Returns a dict with the merge result plus the data needed by
        ``unmerge_entities`` to reverse the operation:
          - ``removed_snapshot``: full registry dict for slug_remove BEFORE
            destruction (canonical_name, aliases, authority, first_seen, ...)
          - ``repointed_triple_ids``: ids of triples whose subject or object
            was rewritten from slug_remove to slug_keep (one entry per
            triple — a self-referencing triple counts once)
          - ``triples_repointed``: count of edge rewrites (one triple may
            contribute up to 2 — preserved for backward compat with callers
            that displayed the old edge count)

        Audit + decision/activity logging happens at the API layer where
        async is available; this method owns the synchronous graph mutation only.
        """
        # Capture the removed entity's full snapshot BEFORE registry.merge()
        # destroys the row. This is the single source of truth for unmerge
        # restoration — preserves every field (decay_condition, first_seen,
        # access_count, last_verified) the audit columns can't denormalize.
        removed_snapshot = self._registry.get(slug_remove)
        if not removed_snapshot:
            return {"merged": False, "reason": "entities not found"}
        removed_snapshot_copy = dict(removed_snapshot)

        if not self._registry.merge(slug_keep, slug_remove):
            return {"merged": False, "reason": "entities not found"}

        # Repoint triples + track which ones were affected (unique by triple id).
        repointed_edge_count = 0
        repointed_triple_ids: list[int] = []
        for t in self._triples:
            triple_changed = False
            if t["subject"] == slug_remove:
                t["subject"] = slug_keep
                repointed_edge_count += 1
                triple_changed = True
            if t.get("object") == slug_remove:
                t["object"] = slug_keep
                repointed_edge_count += 1
                triple_changed = True
            if triple_changed:
                tid = t.get("id")
                if isinstance(tid, int):
                    repointed_triple_ids.append(tid)

        if repointed_triple_ids:
            self._dirty = True
            self._index.rebuild(self._triples)
            self.save()
        else:
            # Even with zero triple repoints, registry mutated → save anyway
            self.save()

        log.info(
            "Entity merge: '%s' into '%s', %d triple references repointed (%d unique triples)",
            slug_remove, slug_keep, repointed_edge_count, len(repointed_triple_ids),
        )
        return {
            "merged": True,
            "slug_keep": slug_keep,
            "slug_remove": slug_remove,
            "triples_repointed": repointed_edge_count,
            "repointed_triple_ids": repointed_triple_ids,
            "removed_snapshot": removed_snapshot_copy,
        }

    def unmerge_entities(self, audit: dict) -> dict:
        """Reverse a destructive merge using its audit record.

        Required audit fields (matches ``entity_resolution_audit`` row shape):
          ``kept_slug``, ``removed_slug``, ``removed_canonical_name``,
          ``removed_entity_type``, ``removed_aliases``,
          ``repointed_triple_ids``, ``evidence`` (optional —
          ``evidence['removed_entity']`` is preferred for lossless restore).

        Returns:
          - ``restored``: bool — True when the entity was resurrected and
            triple reverses were applied
          - ``triples_restored``: int — count of triples whose subject/object
            was successfully rewritten back from kept_slug to removed_slug
          - ``triples_missing``: int — count of audit'd triple ids that no
            longer exist in the graph (deleted or superseded since the merge)
          - ``warnings``: list[str] — human-readable notes about edge cases
            the user may want to inspect (deleted triples, post-merge
            mutations that left a triple no longer pointing at kept_slug)

        Conservative on edge cases — never blocks the unmerge for them,
        only surfaces them as warnings so the user can decide whether to
        accept the partial restoration.
        """
        if not isinstance(audit, dict):
            return {"restored": False, "reason": "audit must be a dict"}

        kept_slug = str(audit.get("kept_slug") or "")
        removed_slug = str(audit.get("removed_slug") or "")
        if not kept_slug or not removed_slug:
            return {"restored": False, "reason": "audit missing kept_slug/removed_slug"}

        # Prefer the lossless full snapshot stored in evidence['removed_entity'];
        # fall back to the denormalized columns when evidence is empty (e.g.,
        # legacy audit row from a future migration that didn't capture it).
        evidence = audit.get("evidence") or {}
        snapshot: dict | None = None
        if isinstance(evidence, dict):
            es = evidence.get("removed_entity")
            if isinstance(es, dict):
                snapshot = dict(es)
        if snapshot is None:
            snapshot = {
                "canonical_name": audit.get("removed_canonical_name", ""),
                "entity_type": audit.get("removed_entity_type") or "thing",
                "aliases": list(audit.get("removed_aliases") or []),
                "authority": "system",
                "status": "active",
            }
        if not snapshot.get("canonical_name"):
            return {"restored": False, "reason": "audit missing removed_canonical_name"}

        if not self._registry.restore(removed_slug, snapshot):
            return {
                "restored": False,
                "reason": f"slug '{removed_slug}' is in use by a different entity",
            }

        # Build the target id set — accept ints OR digit strings (JSON round-trip
        # may stringify ids depending on the audit storage path).
        raw_ids = audit.get("repointed_triple_ids") or []
        target_ids: set[int] = set()
        for raw in raw_ids:
            if isinstance(raw, int):
                target_ids.add(raw)
            elif isinstance(raw, str) and raw.isdigit():
                target_ids.add(int(raw))

        triples_restored = 0
        warnings: list[str] = []
        for t in self._triples:
            tid = t.get("id")
            if not isinstance(tid, int) or tid not in target_ids:
                continue
            target_ids.discard(tid)
            triple_changed = False
            if t["subject"] == kept_slug:
                t["subject"] = removed_slug
                triple_changed = True
            if t.get("object") == kept_slug:
                t["object"] = removed_slug
                triple_changed = True
            if triple_changed:
                triples_restored += 1
            else:
                warnings.append(
                    f"triple {tid} was on the audit list but no longer "
                    f"references '{kept_slug}' (further mutated since the merge)"
                )

        triples_missing = len(target_ids)
        if triples_missing:
            warnings.append(
                f"{triples_missing} triple(s) from the audit are no longer in "
                f"the graph (deleted or superseded since the merge)"
            )

        # Persist whether or not triples changed — registry was definitely mutated.
        if triples_restored:
            self._dirty = True
            self._index.rebuild(self._triples)
        self.save()

        log.info(
            "Entity unmerge: '%s' resurrected from '%s', %d triples restored, "
            "%d missing, %d warnings",
            removed_slug, kept_slug, triples_restored, triples_missing, len(warnings),
        )
        return {
            "restored": True,
            "kept_slug": kept_slug,
            "removed_slug": removed_slug,
            "triples_restored": triples_restored,
            "triples_missing": triples_missing,
            "warnings": warnings,
        }

    def _owner_edge_kept(self, predicate: str, obj_slug: str | None) -> bool:
        """Owner-as-frame keep test: should an owner-touching edge survive?

        True only when the predicate is in the ego allowlist AND, for
        structural predicates (``works_on``), the target is a real
        project/task/goal entity. ``(owner, works_on, <document/concept>)`` is
        extraction noise — a genuine project relationship targets a project
        node. Predicates without a structural-target constraint
        (knows/manages/...) are kept regardless of target. Single source of
        truth for the write gate, the boot prune, and the projection skip.
        """
        if predicate not in self._owner_ego_predicates:
            return False
        allowed_types = _OWNER_STRUCTURAL_TARGET_TYPES.get(predicate)
        if allowed_types is None:
            return True
        if not obj_slug:
            return False
        ent = self._registry.entities.get(obj_slug)
        return bool(ent) and ent.get("entity_type") in allowed_types

    def prime_owner_frame(
        self, canonical_name: str, *, ego_predicates: list[str] | None = None,
    ) -> str | None:
        """Arm the owner-as-frame gate BEFORE :meth:`build` runs.

        Setting ``_owner_slug`` up front lets ``_overlay_spo_edges`` skip
        owner-frame edges while assembling the rendered projection, so the
        graph view never shows the owner hub in the first place (no stale
        projection to rebuild after the post-build data prune). Resolves the
        owner name to its slug, or slugifies deterministically when the
        registry isn't loaded yet (the pre-build case). Returns the owner
        slug, or None for a missing/placeholder name.
        """
        name = (canonical_name or "").strip()
        if not name or name.startswith("["):
            return None
        slug = self._registry.resolve(name) or _slugify(name)
        if not slug:
            return None
        self._owner_slug = slug
        self._owner_ego_predicates = (
            frozenset(ego_predicates) if ego_predicates else _DEFAULT_OWNER_EGO_PREDICATES
        )
        return slug

    def ensure_user_identity(
        self, canonical_name: str, *, labels: list[str] | None = None,
        ego_predicates: list[str] | None = None,
        ghost_slugs: tuple[str, ...] = ("user", "the-user", "the-owner", "vault-owner"),
    ) -> dict:
        """Make the vault owner the FRAME of the graph, not a hub node.

        Idempotent self-healing boot routine. In a personal second brain the
        owner is the viewpoint — nearly everything relates to them by
        construction — so a materialized owner node is tautologically central
        and drowns out the genuinely-central entities. Four complementary
        moves:

        1. **Collapse** any pre-existing ghost ``user`` node into the owner's
           canonical entity (full triple repointing). A node that grew this
           session is merged away on the next boot.
        2. **Prevent** regrowth by aliasing the generic labels to the owner
           slug — :meth:`add` resolves before creating, so future "user"
           facts attach to the owner instead of a new node.
        3. **Arm the owner-as-frame gate** by recording ``_owner_slug`` +
           ``_owner_ego_predicates``, so :meth:`add_triple` rejects new
           owner-touching triples that aren't a genuine interpersonal/
           structural relationship.
        4. **Prune** existing owner edges down to the ego-network: every
           active owner-touching triple whose predicate is NOT in the ego
           allowlist is marked ``retracted`` (reversible — excluded from the
           active graph + degree, not hard-deleted). Preferences/interests
           already live in RELATIONSHIP.md; activity + related_to noise are
           frame artifacts.

        Returns a report dict. Never raises into the boot path.
        """
        name = (canonical_name or "").strip()
        if not name or name.startswith("["):
            return {"ok": False, "reason": "no_owner_name"}

        # Resolve or create the canonical owner entity. authority=explicit +
        # decay never: this fact comes from USER.md, the strongest source.
        owner_slug = self._registry.resolve(name)
        if not owner_slug:
            owner_slug = self._registry.add(
                name, entity_type=EntityType.PERSON,
                authority="explicit", decay_condition="never",
            )
        if not owner_slug:
            return {"ok": False, "reason": "owner_add_failed"}

        # 1. Collapse ghost placeholder slugs into the owner.
        merged_ghosts: list[str] = []
        for ghost in ghost_slugs:
            if ghost == owner_slug:
                continue
            if ghost in self._registry.entities:
                try:
                    res = self.merge_entities(owner_slug, ghost)
                    if res.get("merged"):
                        merged_ghosts.append(ghost)
                except Exception:
                    log.debug("ensure_user_identity: ghost merge failed for %s", ghost, exc_info=True)

        # 2. Seed generic-label aliases so future facts route to the owner.
        seed_labels: list[str]
        if labels is not None:
            seed_labels = list(labels)
        else:
            try:
                # Strategy in YAML (Rule 12); deterministic fallback below.
                from agntspace.infra.language_patterns import load_keywords
                seed_labels = list(
                    load_keywords(
                        "_meta/user-identity-resolution/config/labels.yaml",
                        getattr(self._vault, "vault_dir", None),
                    )
                )
            except Exception:
                seed_labels = []
        if not seed_labels:
            seed_labels = list(_DEFAULT_USER_LABELS)

        aliased = self._registry.seed_user_aliases(owner_slug, seed_labels)

        # 3. Arm the owner-as-frame gate for the rest of the session.
        self._owner_slug = owner_slug
        ego = frozenset(ego_predicates) if ego_predicates else _DEFAULT_OWNER_EGO_PREDICATES
        self._owner_ego_predicates = ego

        # 4. Reconcile existing owner edges with the ego-network allowlist.
        #    BIDIRECTIONAL + marker-based so the allowlist is a live, idempotent
        #    toggle: shrink it → frame edges retract; expand it → previously
        #    frame-pruned-but-now-allowed edges reactivate. The
        #    ``owner_frame_pruned`` marker scopes reactivation to OUR retractions
        #    only — a genuinely user-rejected or temporally-superseded edge is
        #    never resurrected. Retract (not delete) keeps it all reversible.
        pruned = 0
        reactivated = 0
        for t in self._triples:
            if t.get("subject") != owner_slug and t.get("object") != owner_slug:
                continue
            kept = self._owner_edge_kept(t.get("predicate"), t.get("object"))
            status = t.get("status")
            sc = t.get("situational_context")
            if not isinstance(sc, dict):
                sc = {}
            if status == "active" and not kept:
                # Frame edge (or structural predicate with a junk target) →
                # retract + mark as ours.
                t["status"] = "retracted"
                t["epistemic_status"] = "retracted"
                sc["owner_frame_pruned"] = True
                t["situational_context"] = sc
                self._refresh_indexed_fields(t)  # P2.6: status changed
                pruned += 1
            elif status == "retracted" and kept and sc.get("owner_frame_pruned"):
                # Allowlist expanded to cover a previously frame-pruned edge
                # (and it was OURS) → bring it back into the active graph.
                t["status"] = "active"
                t["epistemic_status"] = "believed"
                sc.pop("owner_frame_pruned", None)
                t["situational_context"] = sc
                self._refresh_indexed_fields(t)
                reactivated += 1

        if aliased or merged_ghosts or pruned or reactivated:
            self._dirty = True
            self.save()
        return {
            "ok": True,
            "owner_slug": owner_slug,
            "owner_name": name,
            "merged_ghosts": merged_ghosts,
            "aliases_added": aliased,
            "edges_pruned": pruned,
            "edges_reactivated": reactivated,
            "ego_kept": sorted(
                {
                    t.get("predicate")
                    for t in self._triples
                    if t.get("status") == "active"
                    and (t.get("subject") == owner_slug or t.get("object") == owner_slug)
                }
            ),
        }

    def merge_entities_batch(
        self, pairs: list[tuple[str, str]] | list[dict],
    ) -> dict:
        """Apply many merges in one shot, persisting the graph ONCE at the end.

        The single-merge ``merge_entities`` calls ``self.save()`` after every
        pair, which serialises tens of thousands of triples + entities to JSON
        on every call. On a hot vault (4000+ entities) that's 5-15s per merge
        and the server can crash under contention if a user clicks Apply 30
        times in a row.

        This method runs the entity-registry merges + triple repointings in
        memory for every pair, rebuilds the index ONCE, and saves ONCE. A
        50-pair batch takes roughly the same wall time as one single merge.

        ``pairs`` accepts either ``[(kept, lost), ...]`` tuples or
        ``[{"kept_slug": ..., "lost_slug": ...}, ...]`` dicts so callers can
        pass straight from JSON request bodies.

        Returns ``{merged: int, repointed: int, results: [...], skipped: [...]}``
        with per-pair detail. A bad pair (missing slug, identical slugs)
        ends up in ``skipped`` and never blocks the rest of the batch.
        """
        if not pairs:
            return {"merged": 0, "repointed": 0, "results": [], "skipped": []}

        # Normalize input shape so callers can pass either tuples or dicts.
        normalized: list[tuple[str, str]] = []
        for entry in pairs:
            if isinstance(entry, dict):
                k = str(entry.get("kept_slug", "")).strip()
                r = str(entry.get("lost_slug", "")).strip()
            else:
                k = str(entry[0]).strip() if len(entry) >= 1 else ""
                r = str(entry[1]).strip() if len(entry) >= 2 else ""
            normalized.append((k, r))

        results: list[dict] = []
        skipped: list[dict] = []
        total_repointed = 0
        # Track which lost_slugs have already been merged so chained merges
        # in one batch (A->B, B->C) work — the second pair sees B as the
        # already-merged-into name, but we still want the triple repoint
        # to land on C. We do this naively here: each pair runs sequentially
        # against the live registry; users typically pick non-overlapping
        # pairs from the proposals list, so this is rare.
        for kept_slug, lost_slug in normalized:
            if not kept_slug or not lost_slug:
                skipped.append({
                    "kept_slug": kept_slug,
                    "lost_slug": lost_slug,
                    "reason": "missing_slug",
                })
                continue
            if kept_slug == lost_slug:
                skipped.append({
                    "kept_slug": kept_slug,
                    "lost_slug": lost_slug,
                    "reason": "same_slug",
                })
                continue

            # Capture the BEFORE snapshot per pair so the route handler can
            # write one audit row per merge for non-destructive reversibility.
            # Same shape as the single-merge ``merge_entities`` result.
            removed_snapshot = self._registry.get(lost_slug)
            removed_snapshot_copy = dict(removed_snapshot) if removed_snapshot else {}

            if not self._registry.merge(kept_slug, lost_slug):
                skipped.append({
                    "kept_slug": kept_slug,
                    "lost_slug": lost_slug,
                    "reason": "entities_not_found",
                })
                continue

            repointed = 0
            repointed_triple_ids: list[int] = []
            for t in self._triples:
                triple_changed = False
                if t["subject"] == lost_slug:
                    t["subject"] = kept_slug
                    repointed += 1
                    triple_changed = True
                if t.get("object") == lost_slug:
                    t["object"] = kept_slug
                    repointed += 1
                    triple_changed = True
                if triple_changed:
                    tid = t.get("id")
                    if isinstance(tid, int):
                        repointed_triple_ids.append(tid)

            total_repointed += repointed
            results.append({
                "kept_slug": kept_slug,
                "lost_slug": lost_slug,
                "triples_repointed": repointed,
                "repointed_triple_ids": repointed_triple_ids,
                "removed_snapshot": removed_snapshot_copy,
            })

        # Single index rebuild + save at the end — the whole point of this method.
        if results:
            self._dirty = True
            self._index.rebuild(self._triples)
            self.save()

        log.info(
            "Batch entity merge: %d merged, %d skipped, %d total triple repoints",
            len(results), len(skipped), total_repointed,
        )
        return {
            "merged": len(results),
            "repointed": total_repointed,
            "results": results,
            "skipped": skipped,
        }

    # ── Merge dismissals (persisted) ──
    #
    # When the user reviews a proposal and rejects it, we store the pair
    # so it doesn't re-surface on the next scan. Storage is a tiny JSON
    # file in the vault — no DB table, no migration. Keys are the lossless
    # tuple ``[slug_a, slug_b]`` always sorted, so direction-flipped
    # proposals collide cleanly.

    def load_dismissed_merges(self) -> set[tuple[str, str]]:
        """Read the dismissed-merges set from disk. Returns an empty set
        on first run, missing file, or read error.

        Reads the file directly (NOT via VaultReader.read) because that
        helper parses leading ``{`` as YAML frontmatter and returns empty
        content for JSON files. Same workaround used by
        ``KnowledgeBaseService._read_compile_state`` for the same reason.
        """
        try:
            path = (
                self._vault.paths.resolve(_DISMISSED_MERGES_PATH)
                if getattr(self._vault, "paths", None) is not None
                else self._vault._vault_dir / _DISMISSED_MERGES_PATH
            )
            if not path.exists():
                return set()
            raw = path.read_text(encoding="utf-8")
            if not raw.strip():
                return set()
            data = json.loads(raw)
            if not isinstance(data, list):
                return set()
            out: set[tuple[str, str]] = set()
            for entry in data:
                if isinstance(entry, list) and len(entry) == 2 \
                        and isinstance(entry[0], str) and isinstance(entry[1], str):
                    a, b = sorted([entry[0], entry[1]])
                    out.add((a, b))
            return out
        except Exception:
            log.debug(
                "graph: dismissed_merges.json load failed", exc_info=True,
            )
            return set()

    def save_dismissed_merges(self, dismissed: set[tuple[str, str]]) -> None:
        """Persist the dismissed-merges set to disk. Sorted for readable
        diffs. Always uses ``trust_reason="graph_persist"`` (same as
        triples.json) — these writes are bookkeeping side-effects of
        already-authorized review actions, not user-facing decisions
        in their own right."""
        ordered = sorted(
            (sorted([a, b]) for a, b in dismissed),
            key=lambda p: (p[0], p[1]),
        )
        try:
            self._writer.write(
                _DISMISSED_MERGES_PATH,
                json.dumps(ordered, indent=2, ensure_ascii=False),
                trust_reason="graph_persist",
            )
        except Exception:
            log.debug(
                "graph: dismissed_merges.json save failed", exc_info=True,
            )

    def add_dismissed_merge(self, slug_a: str, slug_b: str) -> bool:
        """Mark a proposal pair as dismissed. Returns True if newly added,
        False if it was already dismissed. Idempotent."""
        if not slug_a or not slug_b or slug_a == slug_b:
            return False
        dismissed = self.load_dismissed_merges()
        a, b = sorted([slug_a, slug_b])
        if (a, b) in dismissed:
            return False
        dismissed.add((a, b))
        self.save_dismissed_merges(dismissed)
        return True

    # ── Merge proposals (suggest-only) ──
    #
    # find_merge_proposals scans the registry for likely-duplicate entity
    # pairs. It is a PURE READ — no entity, triple, status, authority, or
    # weight is mutated by calling it. The intent is to surface candidates
    # to a human-approved review surface (mirroring memory/pending) so the
    # user explicitly sanctions every merge before merge_entities() runs.
    #
    # Two conservative rules ship by default:
    #
    #   1. Comma-prefix rule (high confidence): one entity's canonical name
    #      is exactly the prefix of another's name UP TO the first comma —
    #      e.g. "Abby Okunowo" + "Abby Okunowo, Program Coordinator at CEATI".
    #      News-prose attribution split into two entities by a sloppy LLM run.
    #      The shorter name is kept; the longer one is the duplicate.
    #
    #   2. Embedding cosine ≥ 0.95 (high confidence): same canonical-name
    #      semantic family. Threshold deliberately conservative — modern
    #      multilingual embeddings put close-but-distinct entities (Cathay
    #      Pacific vs Cathay Dragon, Sarah Chen vs Sarah Lee) at 0.85–0.93,
    #      so 0.95 is unlikely to false-positive. The kept slug is chosen
    #      by entity registry ordering (older slug wins) which is a stable,
    #      auditable rule.
    #
    # Pairs with one entity already dismissed (see dismissed_merges) are
    # filtered out so a once-rejected proposal does not re-surface.

    def find_merge_proposals(
        self,
        *,
        embedding_threshold: float = 0.95,
        max_pairs: int = 200,
        dismissed: set[tuple[str, str]] | None = None,
    ) -> list[dict]:
        """Suggest pairs of entities that look like duplicates.

        Memoized wrapper around :meth:`_compute_merge_proposals` — see that
        method for the scan rules. The scan is O(n²) pairwise cosine over the
        registry (5–13s on a hot vault) and the /graph page calls it on every
        visit for a badge count, so the result is cached until a scan input
        changes.

        **Cache key** — ``registry.proposal_version`` (bumped by every entity
        add / merge / retype / re-alias / authority-upgrade / decay / removal
        and by every embedding-cache fill or eviction) plus the two scan
        parameters plus the dismissed set. Reads that merely bump access
        counters do NOT move the version, so a quiet page refresh hits the
        cache; anything that could change a proposal misses it.

        The version is sampled BEFORE the scan and stored with the result, so
        a mutation racing the scan invalidates the entry it produced rather
        than being swallowed by it. One consequence worth knowing: the scan's
        own ``registry.resolve`` calls can opportunistically fill the
        embedding cache, which bumps the version and costs the next call a
        recompute — that converges as the cache fills, and each recompute is
        still bounded by today's cost, never worse.

        Callers get a private deep copy and may mutate it freely.
        """
        # F1 — cross-process freshness: the scheduler's backfill persists
        # vectors to graph.db; pull any rows THIS process hasn't cached yet
        # before sampling the version (a load bumps it → recompute). Cheap
        # when nothing is new (one slug-column SELECT); fail-open always.
        try:
            self._registry.load_persisted_embeddings(missing_only=True)
        except Exception:
            log.debug("merge-proposals: persisted-embedding preload failed", exc_info=True)

        dismissed = dismissed or set()
        key = (
            self._registry.proposal_version,
            float(embedding_threshold),
            int(max_pairs),
            # Order-independent, matching the scan's own dismissal check.
            frozenset(tuple(sorted(pair)) for pair in dismissed),
        )

        with self._merge_proposal_cache_lock:
            cached = self._merge_proposal_cache
            if cached is not None and cached[0] == key:
                return copy.deepcopy(cached[1])

        proposals = self._compute_merge_proposals(
            embedding_threshold=embedding_threshold,
            max_pairs=max_pairs,
            dismissed=dismissed,
        )

        with self._merge_proposal_cache_lock:
            self._merge_proposal_cache = (key, copy.deepcopy(proposals))
        return proposals

    def _compute_merge_proposals(
        self,
        *,
        embedding_threshold: float = 0.95,
        max_pairs: int = 200,
        dismissed: set[tuple[str, str]] | None = None,
    ) -> list[dict]:
        """Run the duplicate scan. Callers go through ``find_merge_proposals``,
        which memoizes this; call it directly only to force a recompute.

        Pure read — no graph mutation. Returns up to ``max_pairs`` proposals
        sorted by confidence descending, each with shape:

            {
                "kept_slug": str,
                "lost_slug": str,
                "kept_name": str,
                "lost_name": str,
                "rule": "comma_prefix" | "digest_prefix"
                        | "parenthetical_acronym" | "embedding_cosine",
                "confidence": float,
                "details": {... rule-specific evidence ...},
            }

        Args:
            embedding_threshold: minimum cosine for the embedding rule.
                0.95 is conservative on purpose — close-but-distinct entities
                live in the 0.85–0.93 range in modern multilingual models.
            max_pairs: cap on returned proposals to keep the review surface
                navigable. Hits are added in this order:
                comma-prefix first (deterministic, always correct), then
                embedding (probabilistic, ranked by score descending).
            dismissed: set of ``(slug_a, slug_b)`` pairs (order-independent —
                both directions checked) that have been rejected and must
                not re-appear. Pass the loaded dismissals from disk.
        """
        import math

        registry = self._registry
        entities = list(registry.entities.items())  # snapshot
        if len(entities) < 2:
            return []

        dismissed = dismissed or set()

        def _is_dismissed(a: str, b: str) -> bool:
            return (a, b) in dismissed or (b, a) in dismissed

        proposals: list[dict] = []
        seen_pairs: set[tuple[str, str]] = set()

        # ── Rule 1: comma-prefix ─────────────────────────────────────────
        # Build a name → list[slug] map so we can find candidates whose
        # name starts with another entity's name + ",".
        name_by_slug: dict[str, str] = {}
        for slug, ent in entities:
            cn = ent.get("canonical_name") or ""
            if cn:
                name_by_slug[slug] = cn

        # For every entity, check if its name appears as a comma-prefix
        # of another entity's name. The shorter wins.
        for slug_short, name_short in name_by_slug.items():
            if not name_short or len(name_short) < 2:
                continue
            prefix = name_short + ","
            for slug_long, name_long in name_by_slug.items():
                if slug_long == slug_short:
                    continue
                if not name_long.startswith(prefix):
                    continue
                # Type compatibility: only propose merge if types are
                # compatible. Same type wins. "thing"/"concept" treated as
                # untyped and merges with anything.
                ent_short = registry.entities.get(slug_short, {})
                ent_long = registry.entities.get(slug_long, {})
                t_short = (ent_short.get("entity_type") or "").lower()
                t_long = (ent_long.get("entity_type") or "").lower()
                untyped = {"", "thing", "concept"}
                if t_short and t_long and t_short != t_long \
                        and t_short not in untyped and t_long not in untyped:
                    continue
                pair = tuple(sorted([slug_short, slug_long]))
                if pair in seen_pairs:
                    continue
                if _is_dismissed(slug_short, slug_long):
                    continue
                seen_pairs.add(pair)
                proposals.append({
                    "kept_slug": slug_short,
                    "lost_slug": slug_long,
                    "kept_name": name_short,
                    "lost_name": name_long,
                    "rule": "comma_prefix",
                    "confidence": 0.95,
                    "details": {
                        "kept_length": len(name_short),
                        "lost_length": len(name_long),
                        "kept_type": ent_short.get("entity_type") or "",
                        "lost_type": ent_long.get("entity_type") or "",
                    },
                })
                if len(proposals) >= max_pairs:
                    return proposals

        # ── Rule 1b: digest / filename prefix (2026-06-08) ──────────────
        # A "Digest: X.md" / "Source: X.pdf" entity is a filename-derived
        # DUPLICATE of the real "X" entity. The cleaned name (prefix +
        # extension stripped) resolves EXACTLY to a different existing entity
        # → deterministic high-confidence merge, just like comma_prefix. Closes
        # the 749 name_collisions the sweep reports (Class D) but can't merge.
        # The sweep's Class E only retracts ZERO-edge colliding digests; this
        # merges the WITH-edges ones (repointing their edges to the real node).
        for slug_dirty, ent_dirty in entities:
            if len(proposals) >= max_pairs:
                return proposals
            raw = ent_dirty.get("canonical_name") or ""
            cleaned = _clean_entity_display_name(raw)
            if not cleaned or cleaned == raw:
                continue  # already-clean name → not a digest duplicate
            try:
                kept_slug = registry.resolve(cleaned)
            except Exception:
                kept_slug = None
            if not kept_slug or kept_slug == slug_dirty:
                continue
            ent_kept = registry.entities.get(kept_slug, {})
            kept_name = ent_kept.get("canonical_name") or ""
            # Require an EXACT (case-insensitive) match — deterministic, never
            # a fuzzy merge.
            if kept_name.strip().lower() != cleaned.strip().lower():
                continue
            t_dirty = (ent_dirty.get("entity_type") or "").lower()
            t_kept = (ent_kept.get("entity_type") or "").lower()
            untyped = {"", "thing", "concept"}
            if t_dirty and t_kept and t_dirty != t_kept \
                    and t_dirty not in untyped and t_kept not in untyped:
                continue
            pair = tuple(sorted([slug_dirty, kept_slug]))
            if pair in seen_pairs or _is_dismissed(slug_dirty, kept_slug):
                continue
            seen_pairs.add(pair)
            proposals.append({
                "kept_slug": kept_slug,
                "lost_slug": slug_dirty,
                "kept_name": kept_name,
                "lost_name": raw,
                "rule": "digest_prefix",
                "confidence": 0.95,
                "details": {
                    "cleaned_name": cleaned,
                    "kept_type": ent_kept.get("entity_type") or "",
                    "lost_type": ent_dirty.get("entity_type") or "",
                },
            })

        # ── Rule 1c: parenthetical acronym (2026-07-18, F5) ─────────────
        # "Full Name (ACRO)" is a redundant DUPLICATE of the standalone
        # "Full Name" OR the standalone "ACRO" — the parenthetical just glues
        # the acronym on. Deterministic EXACT-match on the extracted parts
        # (never fuzzy); measured 16/16 correct on the live vault (Earnings
        # Per Share (EPS), China Central Television (CCTV), FEMA, …). Kept =
        # the standalone, lost = the parenthetical form (its acronym + full
        # name survive as aliases through the merge). SUGGEST-ONLY: it is NOT
        # added to curator.yaml auto_apply_rules, because a generic acronym
        # (AI, OS, SEK) could match an unrelated standalone via the acro path
        # — so the user adjudicates, unlike comma/digest which auto-apply.
        exact_name_to_slug: dict[str, str] = {}
        for slug, ent in entities:
            cn = (ent.get("canonical_name") or "").strip().lower()
            if cn:
                exact_name_to_slug.setdefault(cn, slug)
        for slug_paren, ent_paren in entities:
            if len(proposals) >= max_pairs:
                return proposals
            raw = (ent_paren.get("canonical_name") or "").strip()
            m = _RE_PAREN_ACRONYM.match(raw)
            if not m:
                continue
            long_part = m.group(1).strip()
            acro = m.group(2).strip()
            # Prefer the unambiguous full-name match; fall back to the acronym.
            kept_slug = exact_name_to_slug.get(long_part.lower())
            via = "long"
            if not kept_slug or kept_slug == slug_paren:
                kept_slug = exact_name_to_slug.get(acro.lower())
                via = "acro"
            if not kept_slug or kept_slug == slug_paren:
                continue
            ent_kept = registry.entities.get(kept_slug, {})
            t_paren = (ent_paren.get("entity_type") or "").lower()
            t_kept = (ent_kept.get("entity_type") or "").lower()
            untyped = {"", "thing", "concept"}
            if t_paren and t_kept and t_paren != t_kept \
                    and t_paren not in untyped and t_kept not in untyped:
                continue
            pair = tuple(sorted([slug_paren, kept_slug]))
            if pair in seen_pairs or _is_dismissed(slug_paren, kept_slug):
                continue
            seen_pairs.add(pair)
            proposals.append({
                "kept_slug": kept_slug,
                "lost_slug": slug_paren,
                "kept_name": ent_kept.get("canonical_name") or "",
                "lost_name": raw,
                "rule": "parenthetical_acronym",
                "confidence": 0.90,
                "details": {
                    "long_part": long_part,
                    "acronym": acro,
                    "matched_via": via,
                    "kept_type": ent_kept.get("entity_type") or "",
                    "lost_type": ent_paren.get("entity_type") or "",
                },
            })

        # ── Rule 2: embedding cosine ────────────────────────────────────
        # Only run if the embedding cache has entries. We do NOT trigger
        # backfill here — the user runs that separately. find_merge_proposals
        # operates on whatever is currently cached and degrades silently
        # to comma-prefix only when no embeddings are available.
        emb_cache = getattr(registry, "_embedding_cache", {})
        if not emb_cache:
            return proposals

        # 2026-07-21 — the 33-minute lesson. The original pure-Python
        # pairwise loop carried a comment predicting "~12M cosine ops —
        # still seconds" past 5k entities. Then F1 resurrected the
        # embedding cache (persisted + boot-seeded + backfilled), the
        # cache crossed 9k entities overnight, and the heartbeat's first
        # curator tick ran ~40 BILLION python-loop float ops ON the event
        # loop: one core pinned for ~33 minutes, the scheduler's HTTP
        # dead the whole time, nothing logged. Vectorized now: chunked
        # numpy matmul (BLAS releases the GIL) does the same pass in
        # seconds; without numpy a LARGE cache skips the rule VISIBLY
        # (log.warning) instead of spinning — an honest skip, never a
        # silent cap (Rule 20) and never a silent 30-minute stall.
        _emb_pass_started = time.monotonic()
        norms: dict[str, tuple[list[float], float]] = {}
        for slug, emb in list(emb_cache.items()):
            emb_list = list(emb) if not isinstance(emb, list) else emb
            sq = 0.0
            for x in emb_list:
                sq += float(x) * float(x)
            if sq < 1e-18:
                continue
            norms[slug] = (emb_list, math.sqrt(sq))

        cached_slugs = list(norms.keys())
        emb_hits: list[tuple[float, str, str]] = []

        try:
            import numpy as _np
        except ImportError:  # pragma: no cover — numpy rides with embeddings
            _np = None

        if _np is not None and cached_slugs:
            # Group by dimension (mixed embed models can coexist in the
            # cache); compare only within a group.
            by_dim: dict[int, list[str]] = {}
            for slug in cached_slugs:
                by_dim.setdefault(len(norms[slug][0]), []).append(slug)
            for dim_slugs in by_dim.values():
                if len(dim_slugs) < 2:
                    continue
                matrix = _np.array(
                    [norms[s][0] for s in dim_slugs], dtype=_np.float32,
                )
                matrix /= _np.array(
                    [norms[s][1] for s in dim_slugs], dtype=_np.float32,
                )[:, None]
                n = len(dim_slugs)
                # Chunked upper-triangle scan: peak memory stays at
                # chunk×N instead of N×N (9k×9k float32 would be 324MB).
                chunk = 512
                for start in range(0, n, chunk):
                    stop = min(start + chunk, n)
                    sims = matrix[start:stop] @ matrix.T  # BLAS — GIL released
                    for local_i, row in enumerate(sims):
                        i = start + local_i
                        cols = _np.nonzero(row[i + 1:] >= embedding_threshold)[0]
                        for off in cols:
                            j = i + 1 + int(off)
                            slug_a, slug_b = dim_slugs[i], dim_slugs[j]
                            pair = tuple(sorted([slug_a, slug_b]))
                            if pair in seen_pairs:
                                continue
                            if _is_dismissed(slug_a, slug_b):
                                continue
                            emb_hits.append(
                                (float(row[i + 1 + int(off)]), slug_a, slug_b),
                            )
        elif cached_slugs:
            if len(cached_slugs) > 800:
                log.warning(
                    "Merge-proposal embedding rule SKIPPED: %d cached entities "
                    "need numpy for the vectorized pass (pure-Python pairwise "
                    "at this scale measured ~33 min of blocked event loop, "
                    "2026-07-21). Install the embeddings stack or shrink the "
                    "cache — the comma-prefix + acronym rules still ran.",
                    len(cached_slugs),
                )
            else:
                # Small cache — the pure-Python pass is genuinely fine.
                for i, slug_a in enumerate(cached_slugs):
                    ea, na = norms[slug_a]
                    for slug_b in cached_slugs[i + 1:]:
                        pair = tuple(sorted([slug_a, slug_b]))
                        if pair in seen_pairs:
                            continue
                        if _is_dismissed(slug_a, slug_b):
                            continue
                        eb, nb = norms[slug_b]
                        if len(ea) != len(eb):
                            continue
                        dot = 0.0
                        for x, y in zip(ea, eb, strict=False):
                            dot += float(x) * float(y)
                        cos = dot / (na * nb)
                        if cos >= embedding_threshold:
                            emb_hits.append((cos, slug_a, slug_b))

        _emb_pass_elapsed = time.monotonic() - _emb_pass_started
        if _emb_pass_elapsed > 1.0 or len(cached_slugs) > 1000:
            log.info(
                "Merge-proposal embedding pass: %d entities, %d pairs >= %.2f "
                "in %.2fs (%s)",
                len(cached_slugs), len(emb_hits), embedding_threshold,
                _emb_pass_elapsed, "numpy" if _np is not None else "python",
            )

        # Rank hits by similarity descending.
        emb_hits.sort(key=lambda r: r[0], reverse=True)

        for cos, slug_a, slug_b in emb_hits:
            if len(proposals) >= max_pairs:
                break
            ent_a = registry.entities.get(slug_a, {})
            ent_b = registry.entities.get(slug_b, {})
            t_a = (ent_a.get("entity_type") or "").lower()
            t_b = (ent_b.get("entity_type") or "").lower()
            untyped = {"", "thing", "concept"}
            if t_a and t_b and t_a != t_b \
                    and t_a not in untyped and t_b not in untyped:
                continue
            # Pick keeper: prefer higher authority, then shorter name, then
            # alphabetical slug — deterministic and auditable.
            authority_rank = {"explicit": 3, "system": 2, "inferred": 1}
            auth_a = authority_rank.get(ent_a.get("authority", "inferred"), 1)
            auth_b = authority_rank.get(ent_b.get("authority", "inferred"), 1)
            if auth_a != auth_b:
                kept = slug_a if auth_a > auth_b else slug_b
            else:
                name_a = ent_a.get("canonical_name") or slug_a
                name_b = ent_b.get("canonical_name") or slug_b
                if len(name_a) != len(name_b):
                    kept = slug_a if len(name_a) < len(name_b) else slug_b
                else:
                    kept = slug_a if slug_a < slug_b else slug_b
            lost = slug_b if kept == slug_a else slug_a
            pair = tuple(sorted([slug_a, slug_b]))
            seen_pairs.add(pair)
            proposals.append({
                "kept_slug": kept,
                "lost_slug": lost,
                "kept_name": registry.entities.get(kept, {}).get(
                    "canonical_name", kept,
                ),
                "lost_name": registry.entities.get(lost, {}).get(
                    "canonical_name", lost,
                ),
                "rule": "embedding_cosine",
                "confidence": float(cos),
                "details": {
                    "cosine": float(cos),
                    "kept_type": ent_a.get("entity_type") or "" if kept == slug_a else ent_b.get("entity_type") or "",
                    "lost_type": ent_b.get("entity_type") or "" if kept == slug_a else ent_a.get("entity_type") or "",
                },
            })

        return proposals

    def evaluate_decay(self) -> dict:
        """Evaluate decay conditions on all entities and triples."""
        now = datetime.now(UTC)
        entities_decayed = 0
        triples_decayed = 0

        for t in self._triples:
            if t["status"] != "active":
                continue
            condition = t.get("decay_condition", "never")
            if self._should_decay(condition, t, now):
                t["status"] = "decayed"
                t["decayed_at"] = _now_iso()
                self._refresh_indexed_fields(t)  # P2.6: status changed → drops from active_set
                triples_decayed += 1

        # Decay entities based on their own decay condition.
        # The entity decays if its condition is met — the cascade code below
        # handles individual triples selectively (verified/recent triples survive).
        # Previously required ALL triples to be decayed first, which prevented
        # entity decay when triples had "when:superseded" (never met) conditions.
        newly_decayed_entities: list[str] = []
        for slug, ent in self._registry.entities.items():
            if ent.get("status") == "decayed":
                continue
            condition = ent.get("decay_condition", "never")
            if condition == "never":
                continue
            if self._should_decay(condition, ent, now):
                self._registry.mark_decayed(slug)
                entities_decayed += 1
                newly_decayed_entities.append(slug)

        # Cascade: when an entity decays, decay its triples — BUT skip triples
        # that are individually verified or recently accessed (Fix #5).
        # Previously this was all-or-nothing: if "Project X" entity decayed,
        # even "Project X deadline is June 2026" (actively queried yesterday) died.
        # Build entity→triple index to avoid O(entities × triples) scan.
        if newly_decayed_entities:
            entity_triples: dict[str, list[dict]] = {}
            for t in self._triples:
                if t["status"] != "active":
                    continue
                for slug_key in (t["subject"], t.get("object")):
                    if slug_key:
                        entity_triples.setdefault(slug_key, []).append(t)

        for slug in newly_decayed_entities:
            for t in entity_triples.get(slug, []):
                if t["status"] != "active":
                    continue  # may have been decayed by a previous slug in this loop
                # Skip verified triples — they have independent epistemic ground
                if t.get("epistemic_status") == "verified":
                    continue
                # Skip triples accessed in the last 14 days — still actively relevant
                last_acc = t.get("last_accessed", "")
                if last_acc:
                    try:
                        acc_dt = datetime.fromisoformat(last_acc.replace("Z", "+00:00"))
                        if (now - acc_dt) < timedelta(days=14):
                            continue
                    except ValueError:
                        pass
                t["status"] = "decayed"
                t["decayed_at"] = _now_iso()
                self._refresh_indexed_fields(t)  # P2.6: status changed → drops from active_set
                triples_decayed += 1

        # Orphan decay (tightening F2) — legit-but-unused system entities whose
        # decay_condition defaults to "never", so the loop above never reaches
        # them. Reversible status flip, hard-gated, config-driven (Rule 12).
        # Reported on its OWN line, NOT folded into entities_decayed: under
        # dry_run the count is "would decay" and no status actually flipped, so
        # inflating entities_decayed (the actually-decayed count) would lie.
        orphan_cfg = self._load_curator_block("orphan_decay")
        orphans_decayed = self.decay_orphans(orphan_cfg)
        orphan_mutation = orphans_decayed > 0 and not (
            isinstance(orphan_cfg, dict) and orphan_cfg.get("dry_run", False)
        )

        # Stale-triple decay (tightening E3) — the governed-forgetting loop
        # for neocortical dead weight. Same reporting discipline as the
        # orphan pass: its OWN line, never folded into triples_decayed, and
        # dry_run counts never trigger a save (the F2 dry-run lesson).
        stale_cfg = self._load_curator_block("stale_triple_decay")
        stale_triples_decayed = self.decay_stale_triples(stale_cfg)
        stale_mutation = stale_triples_decayed > 0 and not (
            isinstance(stale_cfg, dict) and stale_cfg.get("dry_run", False)
        )

        if entities_decayed or triples_decayed or orphan_mutation or stale_mutation:
            self._dirty = True
            self.save()
            log.info(
                "Decay: %d entities, %d orphans, %d triples, %d stale-neocortical decayed",
                entities_decayed, orphans_decayed, triples_decayed, stale_triples_decayed,
            )

        return {
            "entities_decayed": entities_decayed,
            "triples_decayed": triples_decayed,
            "orphans_decayed": orphans_decayed,
            "stale_triples_decayed": stale_triples_decayed,
        }

    def _load_curator_block(self, block: str) -> dict:
        """Read one named block from the graph-curator skill YAML (Rule 12).

        Returns ``{}`` when the loader is unwired or the block is absent —
        the decay passes treat that as disabled (fail-safe: no config, no
        decay). Shared by ``orphan_decay`` (F2) and ``stale_triple_decay``
        (E3)."""
        loader = _memory_policy_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return {}
        try:
            cfg = loader.load_skill_config_file("graph-curator", "curator.yaml")
            if isinstance(cfg, dict):
                od = cfg.get(block)
                if isinstance(od, dict):
                    return od
        except Exception:
            log.debug("%s config load failed", block, exc_info=True)
        return {}

    def decay_orphans(self, cfg: dict) -> int:
        """Decay legit-but-unused system orphans (tightening F2). Returns count.

        Pure w.r.t. its ``cfg`` argument (the caller loads it) so it's directly
        testable. An entity is decayed only when ALL hold: degree 0 (no ACTIVE
        triple references it), authority in ``cfg['authorities']`` (default
        ``{'system'}`` — never explicit/user beliefs), older than
        ``cfg['min_age_days']`` by ``first_seen``, and ``access_count == 0`` when
        ``cfg['require_zero_access']``. Decay is a REVERSIBLE status flip
        (``mark_decayed``; a re-assertion revives it), bounded by
        ``cfg['max_per_run']``, and honours ``cfg['dry_run']``. Disabled unless
        ``cfg['enabled']`` — an empty/absent config decays nothing.
        """
        if not isinstance(cfg, dict) or not cfg.get("enabled", False):
            return 0
        authorities = {str(a) for a in (cfg.get("authorities") or ["system"])}
        try:
            min_age_days = int(cfg.get("min_age_days", 90))
            max_per_run = int(cfg.get("max_per_run", 500))
        except (TypeError, ValueError):
            min_age_days, max_per_run = 90, 500
        require_zero = bool(cfg.get("require_zero_access", True))
        dry_run = bool(cfg.get("dry_run", False))
        now = datetime.now(UTC)
        cutoff = timedelta(days=max(0, min_age_days))

        # Degree-0 set: any entity NOT referenced by an active triple.
        active_slugs: set[str] = set()
        for t in self._triples:
            if t.get("status") != "active":
                continue
            if t.get("subject"):
                active_slugs.add(str(t["subject"]))
            if t.get("object"):
                active_slugs.add(str(t["object"]))

        decayed = 0
        for slug, ent in list(self._registry.entities.items()):
            if decayed >= max_per_run:
                break
            if ent.get("status", "active") != "active":
                continue
            if ent.get("authority", "inferred") not in authorities:
                continue
            if slug in active_slugs:
                continue  # has an active edge → not an orphan
            if require_zero and ent.get("access_count", 0):
                continue
            first_seen = str(ent.get("first_seen") or "")
            if not first_seen:
                continue  # unknown age → conservative: keep
            try:
                fs_dt = datetime.fromisoformat(first_seen.replace("Z", "+00:00"))
            except ValueError:
                continue
            if (now - fs_dt) <= cutoff:
                continue
            if not dry_run:
                self._registry.mark_decayed(slug)
                ent["decay_reason"] = "orphan_system_unaccessed"  # audit trail
            decayed += 1
        return decayed

    def decay_stale_triples(self, cfg: dict) -> int:
        """Decay neocortical dead-weight triples (tightening E3). Returns count.

        The governed-forgetting loop the 2026-07-09 audit demanded ("zero
        merge/revise/forget ever — the only real forgetting was manual dev
        cleanup sweeps"), F2-shaped: pure w.r.t. ``cfg``, hard-gated, bounded,
        dry_run-able, reversible. A triple decays only when ALL hold:

        - ``status == "active"`` and ``system_layer == "neocortical"``
          (hippocampal has its own half-life; counterfactual is the
          rejection trail and is never touched),
        - ``authority`` in ``cfg['authorities']`` (default
          ``{'system','inferred'}`` — NEVER a user-explicit belief),
        - ``epistemic_status`` not ``verified`` (independent epistemic
          ground) and not ``contested`` (awaiting a human),
        - ``effective_weight`` present and below
          ``cfg['max_effective_weight']`` — i.e. the decay math has already
          rendered it inert; this pass just makes the forgetting visible,
        - ``access_count == 0`` when ``cfg['require_zero_access']``,
        - older than ``cfg['min_age_days']`` by t_created/first_seen/
          source_date (unknown age → conservative: keep).

        Decay is the same REVERSIBLE status flip ``evaluate_decay`` uses
        (``status="decayed"`` + ``decayed_at`` + ``decay_reason``). It is
        deliberately NOT a rejection: the add_triple re-learn tombstone guard
        matches retracted/rejected_hypothesis only, so a genuine re-encounter
        of a decayed fact re-learns it fresh — forgetting-by-disuse, not
        forbidding. Measured at shipping (2026-07-19): 0 candidates on the
        live vault — correct, not dead: the graph is young and the sources
        are gated; this pass exists for the YEARS horizon (same shape as
        orphan_decay, which was 0 at shipping and activates as cohorts age).
        """
        if not isinstance(cfg, dict) or not cfg.get("enabled", False):
            return 0
        authorities = {str(a) for a in (cfg.get("authorities") or ["system", "inferred"])}
        try:
            max_ew = float(cfg.get("max_effective_weight", 0.05))
            min_age_days = int(cfg.get("min_age_days", 90))
            max_per_run = int(cfg.get("max_per_run", 200))
        except (TypeError, ValueError):
            max_ew, min_age_days, max_per_run = 0.05, 90, 200
        require_zero = bool(cfg.get("require_zero_access", True))
        dry_run = bool(cfg.get("dry_run", False))
        now = datetime.now(UTC)
        cutoff = timedelta(days=max(0, min_age_days))

        decayed = 0
        for t in self._triples:
            if decayed >= max_per_run:
                break
            if t.get("status") != "active":
                continue
            if t.get("system_layer") != "neocortical":
                continue
            if t.get("authority", "inferred") not in authorities:
                continue
            if t.get("epistemic_status") in ("verified", "contested"):
                continue
            ew = t.get("effective_weight")
            if not isinstance(ew, (int, float)) or ew >= max_ew:
                continue
            if require_zero and t.get("access_count", 0):
                continue
            born = str(t.get("t_created") or t.get("first_seen") or t.get("source_date") or "")
            if not born:
                continue  # unknown age → conservative: keep
            try:
                born_dt = datetime.fromisoformat(born.replace("Z", "+00:00"))
            except ValueError:
                continue
            if born_dt.tzinfo is None:
                born_dt = born_dt.replace(tzinfo=UTC)
            if (now - born_dt) <= cutoff:
                continue
            if not dry_run:
                t["status"] = "decayed"
                t["decayed_at"] = _now_iso()
                t["decay_reason"] = "stale_neocortical_weight"  # audit trail
                self._refresh_indexed_fields(t)  # status changed → drops from active_set
            decayed += 1
        return decayed

    @staticmethod
    def _should_decay(condition: str, item: dict, now: datetime) -> bool:
        """Check if a decay condition is met."""
        if not condition or condition == "never":
            return False

        parts = condition.split(":")

        if parts[0] == "after" and len(parts) >= 2:
            days = int(parts[1].rstrip("d"))
            created = item.get("first_seen") or item.get("source_date", "")
            if created:
                try:
                    created_dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    return (now - created_dt) > timedelta(days=days)
                except ValueError:
                    pass

        elif parts[0] == "when" and len(parts) >= 2:
            if parts[1] == "superseded":
                return bool(item.get("superseded_by"))
            if parts[1] == "unaccessed" and len(parts) >= 3:
                days = int(parts[2].rstrip("d"))
                last = item.get("last_accessed", "")
                if last:
                    try:
                        last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
                        return (now - last_dt) > timedelta(days=days)
                    except ValueError:
                        pass

        return False

    def reweight(self) -> None:
        """Recalculate effective weights for all active triples.

        Epistemically sound formula (Phase 6F):
          effective_weight =
              authority × confidence × epistemic × temporal × justification × affective

        where:
          justification = (1 + source_boost) × inference_factor
          affective     = 1.0 + (affective_weight × 0.5)   # 1.0..1.5 multiplier

        Key design principles:
        1. Temporal factor uses last_verified (not last_accessed). Reading a fact
           doesn't make it more true — only verification events reset the clock.
        2. Independent sources (horizontal) boost weight: +0.1 per source, capped +0.5.
           Inference chains (vertical) penalize: 0.95^depth — long chains are fragile.
        3. Epistemic factors treat verified (1.0) as the baseline, not believed.
           Unverified beliefs are penalized because they lack justification.
        4. Verified facts that decay below temporal=0.15 get downgraded to believed
           (reconciles the verified+decayed contradiction).
        5. **Phase 6F**: ``affective_weight`` is a personal-salience multiplier
           in the [1.0, 1.5] range (neutral → maximum affect). Triples about
           emotionally significant people, events, or commitments rank higher
           in queries than logistical trivia at the same epistemic level.
           Cap is 1.5x so affect can never override authority — a strongly
           emotional belief still loses to a user-confirmed fact. Triples
           with affective_weight=0.0 (the default for non-hippocampal-derived
           triples) get multiplier=1.0 → no behavior change → backward compat.
        """
        now = datetime.now(UTC)
        for t in self._triples:
            self._reweight_triple(t, now=now)
        self._dirty = True

    def _reweight_triple(self, t: dict, *, now: datetime | None = None) -> None:
        """Compute + set ``effective_weight`` for one active triple (+ hygiene).

        Extracted from :meth:`reweight` so the SAME formula can run at WRITE
        time (reweight-on-write, 2026-07-06 audit Phase 4). Before this,
        ``reweight()`` was the ONLY writer of ``effective_weight`` and its only
        automated caller is the weekly reflection — so every triple added
        between reflections had ``effective_weight=None``. That is the
        serve/review inversion the audit flagged: the query gate
        (``if ew is not None and ew < min_qw``) auto-PASSES ``None`` while
        :meth:`dream_review_queue` EXCLUDES it (``if ew is None ... continue``)
        — a fresh junk triple was served but unreviewable (Rule 21 inversion).
        Computing the weight at write time closes it: ``ew`` is never ``None``.

        No-op for non-active triples (mirrors ``reweight()``'s
        ``status != "active"`` skip): the weight of a superseded/retracted row
        is left untouched because the status gate excludes it before ``ew`` is
        ever read. Pure per-triple; ``now`` is threaded in by the batch loop so
        all triples share one clock.
        """
        if t.get("status") != "active":
            return
        if now is None:
            now = datetime.now(UTC)

        auth_w = AUTHORITY_WEIGHTS.get(t.get("authority", "inferred"), 1.0)

        # Bayesian confidence: use 25th percentile (lower quartile)
        # when Beta params are available. More evidence → tighter CI
        # → higher lower quartile → higher effective weight. The 25th
        # percentile is conservative without cratering the weight.
        _ca = t.get("conf_alpha")
        _cb = t.get("conf_beta")
        if _ca is not None and _cb is not None and (_ca + _cb) > 0:
            from agntspace.infra.bayesian import beta_ppf
            confidence = beta_ppf(0.25, _ca, _cb)
        else:
            confidence = t.get("confidence", 0.8)

        # Fix 6: Verified is the epistemic baseline (1.0), not a bonus.
        # Unverified beliefs are penalized because they lack full justification.
        epistemic_factors = {
            "verified": 1.0, "believed": 0.7, "uncertain": 0.5,
            "contested": 0.3, "superseded": 0.1, "retracted": 0.0,
        }
        epistemic = epistemic_factors.get(t.get("epistemic_status", "believed"), 0.7)

        # Fix 1 + 4: Temporal factor uses last_verified, not last_accessed.
        # Justification comes from evidence, not retrieval frequency.
        # Half-life of 90 days (verified facts stay strong longer).
        # Falls back to source_date for never-verified facts (shorter 45-day half-life).
        # Temporal factor: knowledge-type-aware half-lives.
        # Episodic facts (events) fade fast; normative (preferences) persist.
        # Verified facts get the full half-life; unverified get 50% of it.
        kt = t.get("knowledge_type", "declarative")
        half_life = _load_memory_policy()["half_lives"].get(kt, 90)

        temporal = 1.0
        verified_at = t.get("last_verified")
        if verified_at:
            try:
                verified_dt = datetime.fromisoformat(verified_at.replace("Z", "+00:00"))
                if verified_dt.tzinfo is None:
                    verified_dt = verified_dt.replace(tzinfo=UTC)
                days_since = max(0, (now - verified_dt).days)
                temporal = 0.5 ** (days_since / half_life)
            except ValueError:
                pass
        else:
            # Unverified: 50% of the knowledge-type half-life
            unverified_half_life = max(14, half_life // 2)
            source = t.get("source_date") or t.get("first_seen", "")
            if source:
                try:
                    source_dt = datetime.fromisoformat(source.replace("Z", "+00:00"))
                    if source_dt.tzinfo is None:
                        source_dt = source_dt.replace(tzinfo=UTC)
                    days_since = max(0, (now - source_dt).days)
                    temporal = 0.5 ** (days_since / unverified_half_life)
                except ValueError:
                    pass

        # Fix #6: Separate independent sources (horizontal credibility) from
        # inference chains (vertical reasoning). Multiple independent sources
        # confirming a fact is genuinely robust. Long inference chains are fragile
        # — break one hop and everything downstream collapses.
        #
        # Sources boost: each independent source adds +0.1 (capped at +0.5)
        # Inference penalty: each hop in the chain REDUCES confidence slightly
        # because inferred facts are only as strong as their weakest premise.
        source_count = len(t.get("source_files", []))
        source_boost = min(0.5, source_count * 0.1)

        justified_by = t.get("justified_by", [])
        inference_depth = len(justified_by)
        # Inferred facts (depth > 0) get penalized: 0.95^depth
        # 1 hop = 0.95, 2 hops = 0.90, 5 hops = 0.77, 10 hops = 0.60
        inference_factor = 0.95 ** inference_depth if inference_depth > 0 else 1.0

        justification = (1.0 + source_boost) * inference_factor

        # Phase 6F: affective weighting. Bound the multiplier to
        # [1.0, 1.5] so neutral-affect triples are unchanged and
        # strong-affect triples get a meaningful but bounded boost.
        try:
            aw = float(t.get("affective_weight", 0.0) or 0.0)
        except (TypeError, ValueError):
            aw = 0.0
        aw = max(0.0, min(1.0, aw))
        affective = 1.0 + (aw * 0.5)

        t["effective_weight"] = (
            auth_w * confidence * epistemic * temporal * justification * affective
        )

        # Fix #3: Reconcile verified status with severe temporal decay.
        # A fact can't be both "verified" and temporally irrelevant — if temporal
        # factor drops below 0.15 (roughly 2.5+ half-lives without re-verification),
        # downgrade to "believed" so queries know it needs re-confirmation.
        if t.get("epistemic_status") == "verified" and temporal < 0.15:
            t["epistemic_status"] = "believed"
            self._refresh_indexed_fields(t)  # P2.6: epistemic_status changed
            log.debug(
                "Triple #%d downgraded verified->believed (temporal=%.3f, "
                "last_verified=%s -- needs re-confirmation)",
                t.get("id", 0), temporal, t.get("last_verified", "?"),
            )

        # Fix C: Recover uncertain triples that have been re-encountered.
        # When a triple is marked uncertain by cascade, it stays uncertain forever
        # even if the fact is re-mentioned later. If the triple has been
        # re-encountered since becoming uncertain (encounter_count > 0 and
        # multiple sources corroborate it), upgrade back to believed.
        if t.get("epistemic_status") == "uncertain":
            sources = len(t.get("source_files", []))
            encounters = t.get("encounter_count", 0)
            # Recovery: 2+ independent sources, or 3+ re-encounters
            if sources >= 2 or encounters >= 3:
                t["epistemic_status"] = "believed"
                self._refresh_indexed_fields(t)  # P2.6: epistemic_status changed
                log.debug(
                    "Triple #%d recovered uncertain->believed "
                    "(sources=%d, encounters=%d)",
                    t.get("id", 0), sources, encounters,
                )

    # ── Wiki-link graph building ──

    def _gil_yield(self, counter: int) -> None:
        """Cooperatively yield the GIL from a CPU-bound build loop.

        Foreground-first: call this every iteration of a hot build loop with a
        monotonically-increasing ``counter``. We only act every
        ``_GIL_YIELD_CHECK_EVERY`` iterations (the check is a cheap float read +
        compare). When a user request arrived within the active window, we do a
        *real* sub-ms sleep — on CPython this definitively releases the GIL so
        the queued event-loop handler runs immediately. When idle, we fall
        through to ``sleep(0)`` so the build stays fast. A missing/unwired
        signal degrades to the legacy ``sleep(0)`` cadence — never breaks.
        """
        if counter % _GIL_YIELD_CHECK_EVERY != 0:
            return
        sig = self._foreground_signal
        if sig is not None:
            try:
                if sig.is_active(_FOREGROUND_ACTIVE_WINDOW_SECONDS):
                    # A user is interacting — hand the GIL to the loop NOW.
                    time.sleep(_GIL_ACTIVE_SLEEP_SECONDS)
                    return
            except Exception:  # noqa: BLE001 - signal is best-effort
                pass
        # Idle (or unwired): keep the build fast with sleep(0), but force a
        # real GIL handoff at a coarse cadence so a quiet CPU-bound walk can't
        # starve the event-loop thread for seconds (Windows sleep(0) doesn't
        # reliably release the GIL). See _GIL_IDLE_FORCE_YIELD_EVERY.
        if counter % _GIL_IDLE_FORCE_YIELD_EVERY == 0:
            time.sleep(_GIL_ACTIVE_SLEEP_SECONDS)
        else:
            time.sleep(0)

    def build(
        self,
        on_progress: Callable[[int, int], None] | None = None,
        *,
        force_full: bool = False,
    ) -> int:
        """Scan vault files, build graphs from [[links]] + SPO overlay + cross-refs.

        Phase 3 of the incremental-build refactor — see
        ``tasks/plan-incremental-graph-build.md``. ``build()`` now uses a
        persistent ``BuildIndex`` (``memory/graph/build_index.json``) to
        skip re-reading unchanged files between server restarts. The
        first boot after upgrade does one full rebuild and writes the
        index; subsequent boots take only the delta.

        Modes:

        - **Full rebuild** — clear graphs, scan every file. Triggered by:
          ``force_full=True``, env var
          ``AGNTSPACE_GRAPH_INCREMENTAL=0``, no usable index on disk
          (first boot or load failure), or change-ratio > 30% (so we
          don't pretend an "almost full" rebuild is incremental).
        - **Incremental** — keep the in-memory graph state from
          ``_load_graph_data`` + the post-loop overlays (which rebuild
          edges from triples), then scan only added + modified files
          and retract deleted ones.

        Known Phase 3 limitation: incremental mode does NOT restore
        wiki-link-graph state for *unchanged* files. The SPO graph IS
        fully restored from triples via ``_overlay_spo_edges``, but raw
        ``[[link]]`` co-mention edges from journal / observation files
        without typed entities are lost until the next full rebuild.
        Phase 4 closes this gap by persisting a ``wikilink_index.json``
        sidecar. For now, ``POST /api/graph/build`` triggers a full
        rebuild whenever the user wants the wiki-link graph fully
        populated.

        If ``on_progress`` is provided, it's called with ``(scanned,
        total)`` at intervals (every 1000 files + once at completion).
        In incremental mode the totals refer to the delta size, not
        the full vault.

        Crash safety: snapshot the prior state and restore on any
        exception. The clear-and-replace stays atomic from the API's
        perspective.
        """
        # Phase 6 — observability: timing + mode capture for the post-build summary
        _build_started_at_iso = _now_iso()
        _build_started_perf = time.monotonic()

        _prior_wikilink = self._wikilink_graph.copy() if self._wikilink_graph.number_of_nodes() else None
        _prior_spo = self._spo_graph.copy() if self._spo_graph.number_of_nodes() else None
        _prior_combined = self._graph.copy() if self._graph.number_of_nodes() else None
        _prior_node_sources = dict(self._node_sources) if self._node_sources else None
        _prior_article_triples = dict(self._article_triples) if self._article_triples else None
        _prior_article_entities = dict(self._article_entities) if self._article_entities else None

        def _restore_prior_state() -> None:
            """Put the previous graph state back when the build aborts."""
            if _prior_wikilink is not None:
                self._wikilink_graph = _prior_wikilink
            if _prior_spo is not None:
                self._spo_graph = _prior_spo
            if _prior_combined is not None:
                self._graph = _prior_combined
            if _prior_node_sources is not None:
                self._node_sources = _prior_node_sources
            if _prior_article_triples is not None:
                self._article_triples = _prior_article_triples
            if _prior_article_entities is not None:
                self._article_entities = _prior_article_entities

        # Capture the restorer on self so the except/cancel handlers below
        # can reach it. We can't just try/except around the whole body because
        # build() is 190 lines and touches self._graph throughout — wrapping
        # at the entry point is the surgical option. Callers that want the
        # old behavior (full teardown on failure) can explicitly call
        # `graph.reset()` before build, but we have no such callers today.
        self.__build_restorer = _restore_prior_state  # noqa: SLF001

        # During bulk graph build we resolve thousands of wikilinks against
        # the registry. Tier 3 (embedding cosine similarity) would fire for
        # every single link, hitting Ollama for a ~1024-dim vector each time.
        # On a 5k-entity vault that's tens of thousands of network round-trips
        # — hours of blocking work AND sustained CPU pressure that pushes the
        # whole process toward OOM. The embedding tier is the RIGHT choice for
        # ambiguous freeform input (chat-turn entity extraction, dream phases)
        # but wrong for wikilinks — those are stable identifiers the user
        # typed deliberately, so the string tiers (exact / alias / sequence
        # matcher) are both sufficient AND 100× faster. Disable the tier for
        # the duration of build() and restore after so other paths keep using
        # it normally. Saved/restored around _load_graph_data + the scan
        # because _overlay_structural_triples and structural resolves ALSO
        # hit registry.resolve.
        _prior_embed_disabled = self._registry._embedding_disabled  # noqa: SLF001
        _prior_fuzzy_disabled = self._registry._fuzzy_disabled  # noqa: SLF001
        self._registry._embedding_disabled = True  # noqa: SLF001
        # Same rationale as embedding disable above, but for Tier 4
        # SequenceMatcher: bulk build processes thousands of wikilinks
        # against a registry that can have 7000+ entities; each Tier 4
        # call iterates ALL entities × name_length² and pins one CPU
        # core for minutes with zero progress (live-measured 2026-04-25:
        # 463 new files × ~50 links each = 23K resolves × 14K entity
        # comparisons each = 322M SequenceMatcher.ratio() calls,
        # indistinguishable from a deadlock). The wikilinks being
        # processed here were typed deliberately by the user against
        # registered entities — Tier 1 (exact slug) and Tier 2 (alias)
        # cover every realistic case. Tier 3/4 are for ambiguous
        # freeform input (chat extraction, dream phases) and stay
        # active for those callers via the restore in finally below.
        self._registry._fuzzy_disabled = True  # noqa: SLF001

        # Load persisted data
        self._load_graph_data()

        # Self-heal: if the registry is empty (first boot, wiped entities.json,
        # or failed load), rebuild it from scanned file frontmatter before the
        # wikilink scan runs — otherwise wikilink canonicalization can't work.
        if not self._registry.entities:
            rebuilt = self.rebuild_registry_from_files()
            if rebuilt:
                log.info("Registry auto-rebuilt from files: %d entities", rebuilt)

        # ----- Phase 3: feature flag + index load -----
        # The flag is read at every build() call so tests can flip it via
        # monkeypatch. Treat absent / blank / falsy values as on; only
        # explicit "0"/"false"/"no"/"off" disables incremental mode.
        flag_raw = os.environ.get("AGNTSPACE_GRAPH_INCREMENTAL", "1").strip().lower()
        incremental_enabled = flag_raw not in ("0", "false", "no", "off")

        index: BuildIndex | None = None
        # Capture whether build_index.json was MISSING vs LOADED-AND-REJECTED.
        # The load() method backs up corrupt indexes (renames the file) as
        # part of recovery, so checking ``index_path.is_file()`` after load
        # can't distinguish "never existed" from "existed but rejected and
        # renamed away during load". We need that distinction below to
        # decide whether the wikilink_index.json watermark is trustworthy.
        index_was_missing = False
        if incremental_enabled:
            index_path = self._resolve_index_path()
            if index_path is not None:
                index_was_missing = not index_path.is_file()
                _bi_start = time.monotonic()
                try:
                    index = BuildIndex(index_path).load()
                except Exception:  # pragma: no cover — defensive
                    log.exception("BuildIndex load failed — falling back to full rebuild")
                    index = None
                log.info(
                    "[build-trace] build_index.load = %.3fs (size=%d entries)",
                    time.monotonic() - _bi_start,
                    len(index.files) if index is not None else -1,
                )

        # ----- Phase 3: stat sweep + filter (cheap, no file reads) -----
        # 2026-05-14 perf — list_files_with_stat (os.scandir) replaces
        # the legacy list_files + per-file Path.stat() pattern. The
        # DirEntry the OS produced during the recursive walk already
        # carries mtime/size — passing it through to _stat_filtered_files
        # via ``precomputed_stats`` skips ~28s of redundant stat syscalls
        # on a 1700-file Windows vault. Falls back gracefully when the
        # method returns empty (pattern unsupported) — old behavior
        # preserved.
        _ls_start = time.monotonic()
        files_with_stat = self._vault.list_files_with_stat(pattern="**/*.md")
        log.info(
            "[build-trace] list_files_with_stat = %.3fs (count=%d)",
            time.monotonic() - _ls_start,
            len(files_with_stat),
        )
        files = [triple[0] for triple in files_with_stat]
        precomputed_stats: dict[Path, tuple[int, int]] | None = (
            {triple[0]: (triple[1], triple[2]) for triple in files_with_stat}
            if files_with_stat
            else None
        )
        if not files:
            # Pattern unsupported by list_files_with_stat (rare) — fall
            # back to legacy list_files + per-file stat. Preserves
            # behavior on edge-case patterns and minimal-install layouts.
            files = self._vault.list_files(pattern="**/*.md")
            precomputed_stats = None
        _sff_start = time.monotonic()
        current_paths, files_by_path = self._stat_filtered_files(
            files, precomputed_stats=precomputed_stats,
        )
        log.info(
            "[build-trace] _stat_filtered_files = %.3fs (input=%d, after_filter=%d)",
            time.monotonic() - _sff_start,
            len(files),
            len(current_paths),
        )

        # ----- Fallback watermark (added 2026-04-25, fix #2) -----
        # When build_index.json is genuinely MISSING (file does not exist),
        # but wikilink_index.json IS present and loaded into
        # self._wikilink_index, use the snapshot's mtime as a "skip files
        # older than this" hint. The snapshot was written at the end of a
        # previous successful build OR by _save_wikilink_index() during
        # steady-state operation, so every file in the snapshot whose
        # mtime is ≤ the snapshot's mtime is already represented in the
        # in-memory state we just loaded via _load_graph_data +
        # _load_wikilink_index. Seeding those files into the BuildIndex
        # with their current stat lets diff() classify them as "unchanged"
        # — turning the next pass into an incremental scan of just newer
        # files.
        #
        # CRITICAL: only fire this when the file is MISSING, not when
        # build_index.json was rejected (corrupt / schema mismatch /
        # fingerprint mismatch). Those rejections signal that the
        # extraction logic changed — wikilink_index.json may be stale
        # too, so the safe path is a full rebuild (existing behavior).
        # The MISSING case is the kill-loop victim — the index never got
        # written because every prior build was killed before completing,
        # but wikilink_index.json was saved separately by routine
        # operations and is still trustworthy.
        if (
            incremental_enabled
            and index is not None
            and index.is_fresh
            and self._wikilink_index
            and index_path is not None
            and index_was_missing  # MISSING from the start — not "loaded but rejected then renamed"
        ):
            try:
                wl_path = self._resolve_wikilink_index_path()
                if wl_path is not None and wl_path.is_file():
                    watermark_ns = wl_path.stat().st_mtime_ns
                    seeded = 0
                    snapshot_paths = set(self._wikilink_index.keys())
                    for relative, stat in current_paths.items():
                        if relative not in snapshot_paths:
                            continue
                        if stat.mtime_ns > watermark_ns:
                            continue  # file modified after the snapshot — re-scan
                        # File represented in the snapshot AND not modified
                        # since — record it as already-processed so diff()
                        # classifies it as unchanged.
                        try:
                            index.record_processed(relative, stat, FileContribution())
                            seeded += 1
                        except Exception:
                            pass  # bookkeeping should never break the build
                    if seeded > 0:
                        index.is_fresh = False  # we now have usable state — incremental can fire
                        log.info(
                            "Graph: seeded %d files into build index from wikilink_index.json watermark "
                            "(snapshot age %.0fs). Next pass will only re-scan files newer than the snapshot.",
                            seeded,
                            (time.time() - watermark_ns / 1e9),
                        )
            except Exception:
                # Watermark seeding is opportunistic — any failure just means we
                # fall back to full rebuild, exactly as if the watermark wasn't
                # available. Never break the build for a watermark hiccup.
                log.debug("Watermark seeding failed (non-fatal) — falling back to full rebuild", exc_info=True)

        # ----- Phase 3: decide mode -----
        delta = None
        use_incremental = (
            incremental_enabled
            and not force_full
            and index is not None
            and not index.is_fresh
        )
        if use_incremental:
            delta = index.diff(current_paths)
            denom = max(1, len(current_paths))
            change_ratio = (len(delta.added) + len(delta.modified)) / denom
            if change_ratio > 0.3:
                log.info(
                    "Graph: %.0f%% of files changed — falling back to full rebuild",
                    change_ratio * 100,
                )
                use_incremental = False
                delta = None
            elif index.files and not self._wikilink_index:
                # Inconsistent state: build_index has entries but the
                # wiki-link snapshot is empty (corrupt / version-mismatched
                # / accidentally deleted). Phase 4 projection would silently
                # do nothing and we'd boot with empty graphs. Fall back to a
                # full rebuild so both indices come back into sync.
                log.warning(
                    "Graph: build_index has %d entries but wikilink_index is empty — full rebuild to resync",
                    len(index.files),
                )
                use_incremental = False
                delta = None

        # ----- Phase 3: execute the chosen branch -----
        edges_created = 0
        scanned_paths: set[str] = set()

        # Diagnostic instrumentation (added 2026-04-25): every major
        # post-load step logs ENTRY+EXIT so the last log line before
        # silence in a hung server pinpoints the runaway. Removed once
        # the loop bug is found and fixed; kept short to stay readable.
        log.info("[build-trace] entering use_incremental=%s, delta=%s files added/%s modified/%s deleted/%s unchanged",
                 use_incremental,
                 len(delta.added) if delta else "—",
                 len(delta.modified) if delta else "—",
                 len(delta.deleted) if delta else "—",
                 len(delta.unchanged) if delta else "—")

        if use_incremental and delta is not None:
            log.info("[build-trace] step=project_wikilink_index BEGIN (snapshot has %d files)", len(self._wikilink_index))
            edges_created = self._project_wikilink_index()
            log.info("[build-trace] step=project_wikilink_index END (edges=%d)", edges_created)

            log.info("[build-trace] step=process_deletions BEGIN (%d files)", len(delta.deleted))
            for path in delta.deleted:
                self._retract_file_contributions(path)
                index.record_deleted(path)
            log.info("[build-trace] step=process_deletions END")

            files_to_scan = [files_by_path[p] for p in (delta.added + delta.modified)]
            log.info("[build-trace] step=scan_files_full BEGIN (delta files to scan=%d)", len(files_to_scan))
            scan_edges, scanned_paths = self._scan_files_full(
                files_to_scan, on_progress,
                index=index, current_paths=current_paths,
            )
            log.info("[build-trace] step=scan_files_full END (scanned=%d, edges_added=%d)",
                     len(scanned_paths), scan_edges)
            edges_created += scan_edges

            log.info(
                "Graph: incremental — %d added, %d modified, %d deleted, %d unchanged "
                "(wiki-link snapshot replayed for %d files)",
                len(delta.added), len(delta.modified), len(delta.deleted), len(delta.unchanged),
                len(self._wikilink_index),
            )
        else:
            log.info("[build-trace] step=full_rebuild_clear BEGIN")
            self._wikilink_graph.clear()
            self._spo_graph.clear()
            self._graph.clear()
            self._node_sources.clear()
            self._article_triples.clear()
            self._article_entities.clear()
            if self._wikilink_index:
                self._wikilink_index = {}
                self._wikilink_index_dirty = True
            log.info("[build-trace] step=full_rebuild_clear END")

            log.info("[build-trace] step=scan_files_full BEGIN (full rebuild — %d files)", len(files))
            edges_created, scanned_paths = self._scan_files_full(
                files, on_progress,
                index=index, current_paths=current_paths,
            )
            log.info("[build-trace] step=scan_files_full END (scanned=%d, edges=%d)",
                     len(scanned_paths), edges_created)

        log.info("[build-trace] step=overlay_structural_triples BEGIN")
        # 2026-05-12 perf: reuse the file list ``build()`` already globbed
        # at line ~4394. A second ``list_files(pattern="**/*.md")`` call
        # was costing 40+ seconds on Wolf's 1700-article Windows vault
        # (per the forensic in this session's instrumentation pass).
        structural_added = self._overlay_structural_triples(files)
        log.info("[build-trace] step=overlay_structural_triples END (added=%d)", structural_added)
        if structural_added:
            log.info("Graph: emitted %d structural triples from project/task/goal files", structural_added)

        log.info("[build-trace] step=overlay_spo_edges BEGIN")
        spo_edges = self._overlay_spo_edges()
        log.info("[build-trace] step=overlay_spo_edges END (edges_added=%d)", spo_edges)
        edges_created += spo_edges

        log.info("[build-trace] step=cross_reference_triples BEGIN")
        xref_count = self._cross_reference_triples()
        log.info("[build-trace] step=cross_reference_triples END (xrefs=%d)", xref_count)

        log.info("[build-trace] step=merge_duplicate_nodes BEGIN")
        merged = self._merge_duplicate_nodes()
        log.info("[build-trace] step=merge_duplicate_nodes END (merged=%d)", merged)
        if merged:
            log.info("Graph merge pass: collapsed %d duplicate nodes", merged)

        log.info("[build-trace] step=persist_build_index BEGIN (scanned_paths=%d)", len(scanned_paths))
        if index is not None:
            for path in scanned_paths:
                stat = current_paths.get(path)
                if stat is not None:
                    index.record_processed(path, stat, FileContribution())
            try:
                index.save()
            except Exception:  # pragma: no cover — defensive, see save() docstring
                log.exception("BuildIndex save failed — non-fatal, next boot will rebuild")
        log.info("[build-trace] step=persist_build_index END")

        log.debug(
            "Knowledge graph built: %d wikilink nodes, %d spo nodes, %d combined edges, "
            "%d entities, %d triples, %d cross-refs",
            self._wikilink_graph.number_of_nodes(), self._spo_graph.number_of_nodes(),
            self._graph.number_of_edges(),
            len(self._registry.entities), len(self._triples), xref_count,
        )
        # Persist triples that were added this build (structural overlay etc.)
        # save() is a no-op if nothing is dirty.
        self.save()

        # Restore both fuzzy tiers to their prior state. Other callers
        # (resolve_detailed from chat / ingest, ambiguous-name handling)
        # rely on them being enabled for semantic matching on ambiguous
        # freeform input. The bulk-build disable is scoped to this
        # function only.
        self._registry._embedding_disabled = _prior_embed_disabled  # noqa: SLF001
        self._registry._fuzzy_disabled = _prior_fuzzy_disabled  # noqa: SLF001

        # ----- Phase 6: capture summary + log one-line outcome -----
        _build_completed_at_iso = _now_iso()
        _build_duration = time.monotonic() - _build_started_perf
        _mode = "incremental" if (use_incremental and delta is not None) else "full"

        if delta is not None:
            _delta_added = len(delta.added)
            _delta_modified = len(delta.modified)
            _delta_deleted = len(delta.deleted)
            _delta_unchanged = len(delta.unchanged)
            _files_processed = _delta_added + _delta_modified
        else:
            _delta_added = 0
            _delta_modified = 0
            _delta_deleted = 0
            _delta_unchanged = 0
            _files_processed = len(scanned_paths)

        self._last_build_summary = {
            "mode": _mode,
            "started_at": _build_started_at_iso,
            "completed_at": _build_completed_at_iso,
            "duration_seconds": round(_build_duration, 3),
            "files_added": _delta_added,
            "files_modified": _delta_modified,
            "files_deleted": _delta_deleted,
            "files_unchanged": _delta_unchanged,
            "files_processed": _files_processed,
            "edges_created": edges_created,
            "total_indexed_files": len(self._wikilink_index),
        }

        # P1.5 — belt-and-braces: build() touches graph state through
        # many paths (registry rebuild, wikilink overlay, structural
        # triples, dedup merge) and most are wired to _dirty=True via
        # the setter, but the post-build summary write is the canonical
        # "build done" signal. Invalidate explicitly here so the next
        # /api/graph/stats call sees the freshly-rebuilt counts.
        self.invalidate_stats_cache()

        if _mode == "incremental":
            log.info(
                "Graph: incremental — %d added + %d modified + %d deleted = %d processed in %.2fs (%d unchanged); %d edges, %d total indexed",
                _delta_added, _delta_modified, _delta_deleted,
                _files_processed, _build_duration, _delta_unchanged,
                edges_created, len(self._wikilink_index),
            )
        else:
            log.info(
                "Graph: full rebuild — %d files in %.2fs, %d edges, %d entities, %d triples",
                _files_processed, _build_duration,
                edges_created, len(self._registry.entities), len(self._triples),
            )

        return edges_created

    def load_projection(self) -> int | None:
        """Boot the in-memory graph from persisted state WITHOUT scanning the vault.

        J3 (2026-07-20) — the multiplexed deployment ran the full
        ``build()`` (vault-wide stat sweep + markdown read + wikilink
        extraction, 50-72s over 57K files) in all THREE processes at
        every boot. The web process owns the build
        (``process_mode.should_own_graph_build``); worker + scheduler
        call this instead:

        - ``_load_graph_data()`` — entities + triples from graph.db
          (delta-synced by every process's flusher, so it is the
          freshest SHARED state) or the JSON fallback, plus the
          wikilink snapshot.
        - ``_project_wikilink_index()`` — replays the co-mention graph
          from the snapshot, exactly what the incremental branch of
          ``build()`` does for unchanged files.
        - Derived overlays: structural triples (``files=None`` →
          bounded glob of ONLY the project/goal/task/agent roots),
          SPO edges, cross-references.

        No vault-wide glob, no stat sweep, no file reads outside the
        structural roots.

        Returns the edge count on success, or ``None`` when the
        persisted projection is unusable (empty registry or missing/
        corrupt/version-mismatched wikilink snapshot) — the caller MUST
        fall back to ``build()``. A merely-STALE snapshot is fine:
        staleness is bounded by the owner's checkpoint saves, and no
        live cross-process reload exists today either way, so the
        loader's staleness model matches the pre-J3 one.

        Deliberately NOT run here (owner-only): ``_merge_duplicate_nodes``,
        ``build_index.json``/``wikilink_index.json`` persistence, and the
        destructive post-build hooks in main.py (ensure_user_identity,
        chat-mention migration, infra-entity prune). The owner persists
        their results; loaders pick them up from graph.db. Per the
        cleanup-keyed-on-unloaded-state lesson (2026-07-20), a loader
        runs NO destructive pass at all.
        """
        started_iso = _now_iso()
        started_perf = time.monotonic()

        # Same bulk-resolve tier disables as build(): the structural
        # overlay hits registry.resolve for every slug reference, and
        # Tier 3/4 would turn a seconds-long projection into minutes.
        # (_project_wikilink_index guards itself, belt and braces.)
        prior_embed_disabled = self._registry._embedding_disabled  # noqa: SLF001
        prior_fuzzy_disabled = self._registry._fuzzy_disabled  # noqa: SLF001
        self._registry._embedding_disabled = True  # noqa: SLF001
        self._registry._fuzzy_disabled = True  # noqa: SLF001
        try:
            self._load_graph_data()

            if not self._registry.entities or not self._wikilink_index:
                # Fresh vault, wiped registry, or missing snapshot — the
                # projection can't represent the vault. Signal the caller
                # to run the full build (which self-heals the registry
                # and rebuilds both indexes).
                log.info(
                    "Graph projection unusable (entities=%d, wikilink snapshot=%d files) "
                    "— falling back to full build",
                    len(self._registry.entities),
                    len(self._wikilink_index),
                )
                return None

            log.info(
                "[build-trace] projection: replaying wikilink snapshot (%d files)",
                len(self._wikilink_index),
            )
            edges_created = self._project_wikilink_index()

            structural_added = self._overlay_structural_triples(None)
            edges_created += self._overlay_spo_edges()
            xref_count = self._cross_reference_triples()

            duration = time.monotonic() - started_perf
            self._last_build_summary = {
                "mode": "projection",
                "started_at": started_iso,
                "completed_at": _now_iso(),
                "duration_seconds": round(duration, 3),
                "files_added": 0,
                "files_modified": 0,
                "files_deleted": 0,
                "files_unchanged": len(self._wikilink_index),
                "files_processed": 0,
                "edges_created": edges_created,
                "total_indexed_files": len(self._wikilink_index),
            }
            self.invalidate_stats_cache()
            log.info(
                "Graph: projection loaded — %d snapshot files, %d edges, %d entities, "
                "%d triples, %d structural, %d xrefs in %.2fs (no vault scan)",
                len(self._wikilink_index), edges_created,
                len(self._registry.entities), len(self._triples),
                structural_added, xref_count, duration,
            )
            return edges_created
        finally:
            self._registry._embedding_disabled = prior_embed_disabled  # noqa: SLF001
            self._registry._fuzzy_disabled = prior_fuzzy_disabled  # noqa: SLF001

    def _resolve_index_path(self) -> Path | None:
        """Return the physical filesystem path for ``build_index.json``.

        Mirrors the resolution pattern used for ``triples.json`` at
        ``_load_graph_data`` (line ~590). Returns ``None`` when no vault
        is wired (test stubs / first-boot pre-init), in which case
        ``build()`` falls back to full-rebuild mode.
        """
        if not self._vault:
            return None
        if self._vault.paths is not None:
            return self._vault.paths.resolve(_BUILD_INDEX_PATH)
        # Bare-vault fallback (no VaultPaths instance — used by some tests)
        return self._vault.vault_dir / _BUILD_INDEX_PATH

    def _resolve_wikilink_index_path(self) -> Path | None:
        """Return the physical filesystem path for ``wikilink_index.json``.

        Used by build()'s watermark-seeding fallback (added 2026-04-25):
        when build_index.json is missing but wikilink_index.json exists,
        the snapshot's mtime serves as a "skip files older than this"
        hint that turns a kill-loop-orphaned vault into an incremental
        scan instead of a 5-minute full rebuild.
        """
        if not self._vault:
            return None
        if self._vault.paths is not None:
            return self._vault.paths.resolve(_WIKILINK_INDEX_PATH)
        return self._vault.vault_dir / _WIKILINK_INDEX_PATH

    def _stat_filtered_files(
        self,
        files: list[Path],
        *,
        precomputed_stats: dict[Path, tuple[int, int]] | None = None,
    ) -> tuple[dict[str, FileStat], dict[str, Path]]:
        """Stat every candidate file, filter by graph-scan rules.

        Returns ``(current_paths, files_by_path)``:

        - ``current_paths[relative] = FileStat(mtime_ns, size)``
        - ``files_by_path[relative] = absolute Path``

        Filter rules MUST stay byte-identical to the per-file gate inside
        ``_scan_files_full`` — adding a rule here without adding it there
        (or vice versa) causes the index to track files the scanner
        ignores, or vice versa, both of which break the diff contract.

        Stat failures (file vanished between list_files and stat) are
        silently dropped.

        **2026-05-14 perf — precomputed_stats fast path.** When the
        caller obtained ``(mtime_ns, size)`` via ``os.scandir()`` (the
        ``VaultReader.list_files_with_stat`` path), pass the mapping
        here to skip the per-file ``Path.stat()`` syscall. On Windows
        + antivirus this saves ~25ms per file (~28s on a 1700-file
        vault). The stat values come from a FRESH walk in the current
        boot — modifications are still detected vs. the persisted
        BuildIndex. Files not present in ``precomputed_stats`` fall
        through to real stat (race-window safety net).
        """
        _SCAN_PREFIXES = (
            "knowledge/", "memory/", "system/identity/", "journal/",
            "system/agents/", "system/skills/", "projects/", "goals/",
        )
        _SKIP_PATTERNS = _GRAPH_SCAN_SKIP_PATTERNS  # arch:deterministic — function-local alias to the module-level constant; consolidated single source of truth
        _SKIP_BASENAMES = _GRAPH_SCAN_SKIP_BASENAMES  # arch:deterministic — function-local alias to the module-level constant

        # 2026-05-13 perf split — separate the cheap filter pass from the
        # expensive stat pass so we can parallelize the latter.
        #
        # Phase 1 (sequential): walk every Path, apply the prefix/skip
        # filters (all string ops, sub-microsecond per file). Build a
        # list of (relative_path, file_path) tuples for files that
        # survive filtering. On Wolf's 1700-file vault this typically
        # narrows to ~700 files and takes <50ms total.
        #
        # Phase 2 (parallel): ThreadPoolExecutor.map() over Path.stat().
        # Each stat is an I/O syscall (Python releases the GIL during
        # it), so threads actually parallelize. 16 workers on Windows +
        # antivirus brings ~30s sequential down to ~3s. Tuning constant
        # at module level (_GRAPH_STAT_WORKERS).
        survivors: list[tuple[str, Path]] = []
        for file_path in files:
            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            if not any(relative.startswith(p) for p in _SCAN_PREFIXES):
                continue
            if any(s in relative for s in _SKIP_PATTERNS) or relative.endswith(".index.md"):
                continue
            # Skip any dot-prefixed path segment (.pytest_cache/, .git/, .venv/, etc.)
            if any(part.startswith(".") for part in relative.split("/") if part):
                continue
            basename = relative.rsplit("/", 1)[-1]
            if basename in _SKIP_BASENAMES:
                continue
            if "memory/summaries/" in relative and relative.count("/") > 2:
                continue
            survivors.append((relative, file_path))

        current_paths: dict[str, FileStat] = {}
        files_by_path: dict[str, Path] = {}
        if not survivors:
            return current_paths, files_by_path

        # 2026-05-14 perf — precomputed_stats fast path. When the caller
        # walked via ``VaultReader.list_files_with_stat`` (os.scandir),
        # the DirEntry already carried mtime/size. Reuse those values
        # instead of a second per-file Path.stat() syscall.
        needs_real_stat: list[tuple[str, Path]] = []
        skipped_via_scandir = 0
        if precomputed_stats:
            for relative, file_path in survivors:
                pre = precomputed_stats.get(file_path)
                if pre is None:
                    # File appeared in survivors but not in precomputed dict —
                    # extremely rare (filter divergence) but real-stat anyway.
                    needs_real_stat.append((relative, file_path))
                    continue
                mtime_ns, size = pre
                current_paths[relative] = FileStat(
                    mtime_ns=mtime_ns, size=size,
                )
                files_by_path[relative] = file_path
                skipped_via_scandir += 1
        else:
            needs_real_stat = list(survivors)

        if needs_real_stat:
            def _stat_one(item: tuple[str, Path]) -> tuple[str, Path, os.stat_result] | None:
                """I/O-bound worker — runs in a thread, GIL released during syscall."""
                relative, file_path = item
                try:
                    return relative, file_path, file_path.stat()
                except OSError:
                    # File vanished between list_files and stat — same
                    # silent-drop behavior as the legacy sequential version.
                    return None

            # Bound the worker count by the actual workload so we don't
            # spawn 16 threads to stat 5 files.
            worker_count = max(1, min(_GRAPH_STAT_WORKERS, len(needs_real_stat)))
            with ThreadPoolExecutor(max_workers=worker_count) as pool:
                for result in pool.map(_stat_one, needs_real_stat):
                    if result is None:
                        continue
                    relative, file_path, st = result
                    current_paths[relative] = FileStat(
                        mtime_ns=st.st_mtime_ns, size=st.st_size,
                    )
                    files_by_path[relative] = file_path

        if precomputed_stats:
            log.info(
                "[build-trace] _stat_filtered_files scandir fast path: "
                "reused %d DirEntry stats, real-stat'd %d (saved ~%.1fs)",
                skipped_via_scandir, len(needs_real_stat),
                skipped_via_scandir * 0.025,
            )

        return current_paths, files_by_path

    # ── 2026-06-03 graph-quality cleanup sweep ────────────────────────────
    def sweep_junk(self, *, dry_run: bool = True) -> dict:
        """Reversibly clean audit-identified noise from the existing graph.

        Companion to the four boundary guards (which stop NEW junk). This
        cleans what already accumulated. Every change is reversible:

          - **Edge retraction** flips ``status``/``epistemic_status`` to
            ``retracted`` + stamps ``t_expired``. The row is preserved and
            excluded from active queries; flip back to restore.
          - **Name cleaning** rewrites ``canonical_name`` and preserves the
            original as an alias (so old-form lookups still resolve).

        Retracts (high-confidence classes from the audit):
          A. Entity-range edges with a null/empty object (malformed — point
             at nothing). Literal-range edges (status_is, dates) are exempt.
          B. ``depicts`` edges whose object is all UI chrome (screenshot
             button labels like "like-repost-send").
          C. ``references`` edges whose object is a stopword (``agntspace``)
             or a filename slug (``...-md``) — self-referential provenance
             noise.

        Cleans:
          D. Entity display names carrying a pipeline prefix ("Digest: ")
             and/or a file extension (".md"). Skipped on collision with a
             different existing entity (reported, not merged).

        Retracts (more classes):
          E. Orphan dirty-named entities (Digest:/file-ext name, zero active
             edges) — entity-list bloat shadowing a real document node.
          F. Image-as-source figure residue: figure entities
             ("<src>-page<N>-img<J>") whose ``part_of`` points at a STANDALONE
             image (pasted screenshot / ``img-<hash>`` / uuid / timestamp),
             their edges, and the now-orphaned image-source node. Figures of
             REAL documents (Phase 5 v2 feature) are KEPT.
          G. Sentence-shaped entity fallback edges (2026-06-08): ``related_to``
             / ``about_entity`` / ``about_concept`` edges whose subject OR
             object is an opinion/declarative SENTENCE that leaked in as a
             ``thing``/``concept`` node ("VRD is not a good place to work").
             The edge AND the now-orphaned sentence-node are retracted. Scoped
             to thing/concept + non-filename, so ``decision``-record and
             ``event``-summary entities are untouched.
          H. Fabricated ``related_to`` edges (2026-06-08): ``system``-authority
             ``related_to`` edges whose cited evidence (own + justified-by
             source quotes/notes) mentions NEITHER endpoint by name — the deep
             dream exploding one unrelated episode into many proper-noun edges
             (``anders -> guadalajara`` from a Spanish-restaurant quote).
             High-precision: user-``explicit`` edges and edges with no evidence
             (can't confirm fabrication from absence) are KEPT; an edge is
             retracted only when the source demonstrably does not mention it.
          I. Value-shaped + structural junk ENTITIES (2026-07-06 epistemic
             audit): date / currency-amount / bare-number / ``{template}`` /
             stringified-collection / HTML-residue / file-path names that leaked
             in as graph nodes before the write gate existed. The node AND every
             edge touching it are retracted. Uses the SAME ``is_junk_entity_name``
             classifier the write gate uses, so the cleanup and the gate can
             never disagree. Filenames (C/D/E) and mistyped-but-well-named
             entities (a retype problem, not a name problem) are left untouched.
          J. System-state meta-triples (2026-07-06 audit RC3): ``had_deviation``
             (heartbeat errors), ``trusts_in`` (trust levels) and
             ``(guardian, blocks, …)`` — operational state SystemBridge mirrored
             into the graph as believed facts. The source writes are removed;
             these legacy rows are retracted as re-derivable non-knowledge.
          K. Daily-memory self-narration (2026-07-06 audit RC3 cleanup): triples
             the daily-memory self-extraction lane produced before it was
             disabled (commit d9a37d31). Scoped by SOURCE — retracted only when
             EVERY ``source_file`` is a daily-memory synthesis file
             (``memory_YYYY-MM-DD``), so a triple ALSO grounded in a real source
             survives. system/inferred authority only. On the live vault: 150
             pure self-narration edges retracted, 5 multi-sourced rows (incl.
             ``paulius participated_in walpurgis-night``) preserved. The lane is
             closed so this converges; reversible via ``unsweep_junk``.
          L. Internal-pipeline-vocabulary entities (2026-07-09 finance-pipeline
             audit): process artifacts the finance/anomaly pipeline minted as
             world-knowledge nodes (``anomaly-flag``,
             ``foreign-currency-transaction``, ``new-receipt-ingest``). The node
             AND every touching edge are retracted — which cascades away the
             category-error edges (``org example_of foreign-currency-transaction``)
             for free. Type-scoped to thing/concept/event/task + system/inferred
             authority, so legit ``skill``/``ai_agent`` nodes survive. Vocabulary
             in junk-patterns.yaml ``pipeline_vocabulary`` (Rule 12).
          M. Two-organization merge entities (2026-07-09): receipt/shopping-list
             extraction glued two merchants into one node (``Plantagen and
             Bauhaus``). Retracted ONLY when the slug, split on a
             ``conjunction_tokens`` marker, yields >= 2 DISTINCT active
             ``organization`` halves (whole-segment or trailing-component match)
             — so legitimate compound names (NIST, "Marks and Spencer") with no
             standalone org halves are KEPT.

        ``dry_run=True`` (default) computes counts + writes nothing. When
        applied, an audit artifact is written to
        ``memory/graph/sweep-audit-<ts>.json`` listing every change for
        reversal via :meth:`unsweep_junk`.

        Returns a dict of per-class counts + (on apply) the audit path.
        """
        now = _now_iso()
        retracted_ids: list[int] = []
        by_class = {"null_object": 0, "depicts_chrome": 0, "references_noise": 0, "image_figure": 0, "sentence_entity": 0, "fabricated_related": 0, "value_structural_junk": 0, "system_state": 0, "self_narration": 0, "pipeline_vocab": 0, "org_merge": 0, "literal_relationship": 0, "bad_category": 0}
        renamed: list[dict] = []
        name_collisions: list[str] = []
        retracted_entities: list[str] = []

        stopword_targets = {"agntspace"}
        filename_suffixes = (
            "-md", "-pdf", "-pptx", "-ppt", "-docx", "-doc", "-csv",
            "-json", "-jsonl", "-yaml", "-yml", "-png", "-jpg", "-jpeg",
            "-html", "-xlsx",
        )
        chrome = _SWEEP_UI_CHROME_WORDS
        reg = self._registry
        entities = getattr(reg, "_entities", {}) or {}
        by_id = {t.get("id"): t for t in self._triples}  # for class-H justified_by lookup

        # ── Class G helper (2026-06-08) ──────────────────────────────────
        # True iff *slug* is an opinion/declarative SENTENCE masquerading as
        # an entity — the VRD class ("VRD is not a good place to work"). Scoped
        # to ``thing``/``concept`` so legitimate long-named records (decision
        # records of type ``decision``, event summaries of type ``event``) are
        # NEVER touched. Filename junk ("Digest: X.md") is left to classes
        # C/D/E. The shared >6-word/>60-char gate decides "is a sentence".
        _sentence_types = {"thing", "concept"}
        _sentence_preds = {"related_to", "about_entity", "about_concept"}

        def _is_sentence_entity(slug: str) -> bool:
            ent = entities.get(slug)
            if not ent or ent.get("status", "active") != "active":
                return False
            if ent.get("entity_type") not in _sentence_types:
                return False
            name = ent.get("canonical_name", "")
            low = name.lower()
            if low.endswith(filename_suffixes) or low.endswith(_JUNK_FILE_EXTENSIONS):
                return False  # filename junk → handled by C/D/E
            # Sentence class = junk-by-LENGTH only. Hard shapes (dates, amounts,
            # {templates}, collections) are Class I's job — keep G and I mutually
            # exclusive so nothing is double-counted and each stays semantically
            # honest ("sentence" really means a sentence, not an amount).
            return is_junk_entity_name(
                name, skill_loader=self._skill_loader
            ) and not is_hard_shape_junk_name(name, skill_loader=self._skill_loader)

        def _retract(t: dict) -> None:
            if not dry_run:
                t["status"] = "retracted"
                t["epistemic_status"] = "retracted"
                t["t_expired"] = now
            retracted_ids.append(t.get("id"))

        # ── Edge classes A/B/C ──
        for t in self._triples:
            if t.get("status") != "active":
                continue
            pred = t.get("predicate", "")
            obj = t.get("object")
            obj_empty = obj is None or not str(obj).strip()

            # J. system-state meta-triples (2026-07-06 audit RC3): heartbeat
            #    deviations, trust levels, Guardian blocks that SystemBridge
            #    mirrored into the graph as believed facts. Checked FIRST because
            #    these are LITERAL-valued (object=None + object_literal set), so
            #    the null-object guard below would otherwise `continue` past
            #    them. Source writes removed; retract the legacy rows as
            #    re-derivable non-knowledge. SystemBridge was the only writer
            #    (verified). arch:deterministic — a fixed set of system predicates.
            if pred in ("had_deviation", "trusts_in") or (
                pred == "blocks" and str(t.get("subject", "")) == "guardian"
            ):
                _retract(t)
                by_class["system_state"] += 1
                continue

            # K. daily-memory self-narration (2026-07-06 audit RC3 cleanup):
            #    the output of the daily-memory self-extraction lane, now
            #    DISABLED (commit d9a37d31). `generate_daily_memory` ran LLM
            #    triple extraction over its own synthesis, which is assembled
            #    from activity logs and heavily narrates the agent's OWN
            #    operations — a live sample found ~90% self-narration
            #    (``light-dream created 22-hippocampal-triples``, ``watcher-
            #    ingest status_is dormant``, ``news-watcher collaborates_with
            #    fact-checker``). Scoped by SOURCE: retract only when EVERY
            #    source_file is a daily-memory synthesis file — so a triple
            #    ALSO grounded in a real source (journal/chat/ingest) SURVIVES
            #    (``paulius participated_in walpurgis-night`` has 7 sources and
            #    is KEPT). system/inferred authority only; user-explicit is
            #    never touched. The lane is closed, so this converges (no new
            #    daily-memory-sourced rows form). Reversible via unsweep_junk.
            if t.get("authority") in ("system", "inferred"):
                _k_sfs = t.get("source_files") or []
                if _k_sfs and all(
                    _DAILY_MEMORY_SOURCE_RE.search(str(s)) for s in _k_sfs
                ):
                    _retract(t)
                    by_class["self_narration"] += 1
                    continue

            # N. receipt-field literal on a PURE-RELATIONSHIP predicate
            #    (2026-07-09 receipt-field audit): related_to/mentions/about_*
            #    with a literal object that is a TRANSACTION FIELD — amount,
            #    date, bare number, hex draft-id, duplicate-flag hash — the
            #    light-dream attached to merchants. These slip Class A below,
            #    which KEEPS every object_literal edge to protect status_is /
            #    is_a / part_of literals. Scoped to the 4 pure-relationship
            #    predicates AND gated by _is_receipt_field_literal so a legit
            #    episodic PROSE literal (``(user, said, "we should ship Friday")``)
            #    survives. The write gate blocks new ones; this cleans legacy.
            #    Reversible via unsweep_junk.
            if (
                pred in _PURE_RELATIONSHIP_PREDICATES
                and obj is None
                and _is_receipt_field_literal(
                    t.get("object_literal"), skill_loader=self._skill_loader
                )
            ):
                _retract(t)
                by_class["literal_relationship"] += 1
                continue

            # O. sells_category → non-category entity (2026-07-09 receipt-field
            #    audit): the free-form finance import fuzzy-resolved a category
            #    onto a person / document / organization / place / event node —
            #    a store cannot "sell" a boat model, a car or a person. Retract;
            #    the write-time negative gate in finance.graph_fold stops new
            #    ones. Category / concept / thing objects are KEPT (novel retail
            #    slugs outside the fixed taxonomy stay valid). arch:deterministic.
            if pred == "sells_category" and obj:
                _oe = entities.get(str(obj), {})
                if (
                    _oe.get("status", "active") == "active"
                    and _oe.get("entity_type") in _NON_CATEGORY_TYPES
                ):
                    _retract(t)
                    by_class["bad_category"] += 1
                    continue

            # A. entity-range edge with no object
            if obj_empty:
                # An edge carrying a value in ``object_literal`` is a LITERAL
                # edge, not "pointing at nothing" — even when the predicate's
                # nominal ontology range is entity. The skill-file scan mints
                # ``(skill, is_a, literal:"skill")`` and
                # ``(skill, part_of, literal:"core")`` this way; add_triple
                # exempts them from its own null-object guard (the ``is_literal``
                # branch), so the sweep MUST mirror that. Without this check
                # Class A retracted ~342 legitimate skill-metadata edges every
                # run, and the next graph build re-created them → endless churn
                # that masqueraded as a "null-object regenerator" (2026-06-08).
                if str(t.get("object_literal") or "").strip():
                    continue  # literal value present → keep
                pdef = get_predicate(pred)
                # range is None for literal-valued predicates → legit null obj.
                if pdef is not None and pdef.range is not None:
                    _retract(t)
                    by_class["null_object"] += 1
                    continue
                # Unknown predicate (not in ontology) with empty obj is also
                # malformed — related_to fallbacks land here.
                if pdef is None:
                    _retract(t)
                    by_class["null_object"] += 1
                    continue
                continue  # literal-range with null obj → keep

            obj_slug = str(obj).lower()

            # B. depicts → all-UI-chrome object
            if pred == "depicts":
                words = [w for w in obj_slug.split("-") if w.isalpha()]
                if words and all(w in chrome for w in words):
                    _retract(t)
                    by_class["depicts_chrome"] += 1
                    continue

            # C. references → stopword / filename-slug object
            if pred == "references":
                if obj_slug in stopword_targets or obj_slug.endswith(filename_suffixes):
                    _retract(t)
                    by_class["references_noise"] += 1
                    continue

            # G. fallback edge (related_to / about_*) whose subject OR object
            #    is a sentence-shaped entity — the VRD "weird connection" class.
            if pred in _sentence_preds:
                if _is_sentence_entity(str(t.get("subject", ""))) or _is_sentence_entity(str(obj)):
                    _retract(t)
                    by_class["sentence_entity"] += 1
                    continue

            # H. fabricated related_to (2026-06-08): system-authority related_to
            #    whose cited evidence mentions NEITHER endpoint — the deep
            #    dream exploding one unrelated episode into many proper-noun
            #    edges (anders -> guadalajara from a Spanish-restaurant quote).
            #    User-explicit edges are NEVER touched; no-evidence edges are
            #    KEPT (can't confirm fabrication from absence).
            if pred == "related_to" and t.get("authority") == "system":
                if _related_to_evidence_unsupported(t, by_id, entities):
                    _retract(t)
                    by_class["fabricated_related"] += 1
                    continue

        # ── Class D: clean dirty entity display names ──
        for slug, ent in list(entities.items()):
            raw = ent.get("canonical_name", "")
            if not raw:
                continue
            cleaned = _clean_entity_display_name(raw)
            if cleaned == raw:
                continue
            # Collision: cleaned name already resolves to a DIFFERENT entity →
            # don't auto-merge, leave it dirty + report.
            existing = None
            try:
                existing = reg.resolve(cleaned)
            except Exception:
                existing = None
            if existing and existing != slug:
                name_collisions.append(slug)
                continue
            renamed.append({"slug": slug, "old": raw, "new": cleaned})
            if not dry_run:
                aliases = ent.setdefault("aliases", [])
                if raw not in aliases:
                    aliases.append(raw)
                ent["canonical_name"] = cleaned

        # ── Class E: retract orphan dirty-named entities (zero active edges) ──
        # The audit found 516 "Digest: X.md" thing-duplicates that shadow a
        # real document node but carry NO active edges — pure entity-list
        # bloat. Retract (status flip, reversible) only when BOTH: (a) the name
        # is dirty (cleaned != raw — a Digest:/Source: prefix or file
        # extension), AND (b) the entity has zero active edges, so nothing is
        # lost. Entities WITH edges (real provenance) and already-cleaned
        # entities (class D, which ran above) are left untouched.
        active_slugs: set[str] = set()
        for t in self._triples:
            if t.get("status") != "active":
                continue
            if t.get("subject"):
                active_slugs.add(str(t["subject"]))
            if t.get("object"):
                active_slugs.add(str(t["object"]))
        for slug, ent in list(entities.items()):
            if ent.get("status", "active") != "active":
                continue
            raw = ent.get("canonical_name", "")
            if not raw or _clean_entity_display_name(raw) == raw:
                continue  # clean name → not an orphan-junk candidate
            if slug in active_slugs:
                continue  # has active edges → keep (might be real provenance)
            retracted_entities.append(slug)
            if not dry_run:
                ent["status"] = "retracted"

        # ── Class G-orphan: retract sentence-shaped entities left edgeless ──
        # Once class G's fallback edges die, the opinion-sentence node they
        # pointed at is pure bloat. Reuses ``active_slugs`` (above): on apply
        # the G edges are already retracted so the node correctly reads as
        # orphaned; in dry_run this conservatively under-counts, matching the
        # class-E pattern. ``_is_sentence_entity`` scopes it to thing/concept
        # non-filename sentences, so nothing class C/D/E owns is double-touched.
        for slug, ent in list(entities.items()):
            if ent.get("status", "active") != "active":
                continue
            if slug in active_slugs:
                continue
            if not _is_sentence_entity(slug):
                continue
            retracted_entities.append(slug)
            if not dry_run:
                ent["status"] = "retracted"

        # ── Class F: retract image-as-source figure residue ──
        # Figure entities ("<source>-page<N>-img<J>") whose part_of points to a
        # STANDALONE image (pasted screenshot / img-<hash> / uuid / timestamp /
        # image-ext) are the abolished image-as-source anti-pattern — NOT the
        # Phase 5 v2 "figure inside a real PDF" feature (those point at a real
        # document and are KEPT). Retract the figure, its edges (part_of +
        # screenshot-noise depicts), and the source-image node IF it becomes a
        # zero-edge orphan. depicts-TARGET concepts are never touched — only
        # their junk edges die. Self-healing: re-detects on every sweep run.
        fig_subj: dict[str, list[dict]] = {}
        fig_obj: dict[str, list[dict]] = {}
        for t in self._triples:
            if t.get("status") != "active":
                continue
            s = t.get("subject")
            o = t.get("object")
            if s:
                fig_subj.setdefault(str(s), []).append(t)
            if o:
                fig_obj.setdefault(str(o), []).append(t)

        figures: set[str] = set()
        for slug, ent in list(entities.items()):
            if ent.get("status", "active") != "active":
                continue
            if not _FIGURE_SLUG_RE.search(slug):
                continue
            parents = [
                t.get("object")
                for t in fig_subj.get(slug, [])
                if t.get("predicate") == "part_of" and t.get("object")
            ]
            if parents:
                # KEEP figures of a real document; retract only image-source figures.
                if all(_is_image_source_slug(str(p), entities) for p in parents):
                    figures.add(slug)
            else:
                stem = _FIGURE_SLUG_RE.sub("", slug)
                if _is_image_source_slug(stem, entities):
                    figures.add(slug)

        # edges touching a figure (its part_of + depicts)
        fig_edge_ids: set = set()
        for t in self._triples:
            if t.get("status") != "active":
                continue
            if t.get("subject") in figures or t.get("object") in figures:
                fig_edge_ids.add(t.get("id"))

        # source-image nodes orphaned once their figure's edges are retracted
        cand_sources: set[str] = set()
        for f in figures:
            for t in fig_subj.get(f, []):
                if t.get("predicate") == "part_of" and t.get("object"):
                    cand_sources.add(str(t["object"]))
        orphan_sources: list[str] = []
        for s in cand_sources:
            if s in figures:
                continue
            se = entities.get(s)
            if not se or se.get("status", "active") != "active":
                continue
            if not _is_image_source_slug(s, entities):
                continue
            survives = any(
                t.get("id") not in fig_edge_ids
                for t in (fig_subj.get(s, []) + fig_obj.get(s, []))
            )
            if not survives:
                orphan_sources.append(s)

        for t in self._triples:
            if t.get("id") in fig_edge_ids and t.get("status") == "active":
                _retract(t)
                by_class["image_figure"] += 1
        for slug in sorted(figures) + orphan_sources:
            ent = entities.get(slug)
            if ent and ent.get("status", "active") == "active":
                retracted_entities.append(slug)
                if not dry_run:
                    ent["status"] = "retracted"

        # ── Class I: value-shaped + structural junk entities (2026-07-06) ──
        # The epistemic audit's headline junk: dates ("2020-05-26"), currency
        # amounts ("109-00-sek"), bare numbers ("11"), template placeholders
        # ("{title}"), stringified collections ("['BILTEMA', 'PLANTAGEN', ...]"),
        # HTML-entity residue and file-path names became ENTITIES via the
        # pre-gate write paths. The shipped write gate (is_junk_entity_name)
        # now blocks NEW ones; this retracts the EXISTING nodes + every edge
        # touching them. Scoped to names the gate flags that are NOT filenames
        # (classes C/D/E own those) and NOT already retracted by G/E/F above.
        # Mistyped-but-well-named entities (a dam disaster typed "person") are
        # a TYPE problem, not a NAME problem — is_junk_entity_name passes them,
        # so they are untouched here (that is the deferred retype pass). Every
        # change is reversible via the same audit artifact + unsweep_junk.
        already_retracted = set(retracted_entities)
        junk_entity_slugs: set[str] = set()
        for slug, ent in list(entities.items()):
            if ent.get("status", "active") != "active":
                continue
            if slug in already_retracted:
                continue
            name = ent.get("canonical_name", "")
            if not name:
                continue
            low = name.lower()
            # Filenames are classes C/D/E's job — don't double-handle.
            if low.endswith(filename_suffixes) or low.endswith(_JUNK_FILE_EXTENSIONS):
                continue
            # HARD shapes only (dates/amounts/numbers/{templates}/collections/
            # HTML/paths/placeholders) — NOT length-based sentence junk, which
            # class G resolves with structural-edge context.
            if is_hard_shape_junk_name(name, skill_loader=self._skill_loader):
                junk_entity_slugs.add(slug)
        if junk_entity_slugs:
            for t in self._triples:
                if t.get("status") != "active":
                    continue
                if (
                    str(t.get("subject", "")) in junk_entity_slugs
                    or str(t.get("object", "")) in junk_entity_slugs
                ):
                    _retract(t)
                    by_class["value_structural_junk"] += 1
            for slug in sorted(junk_entity_slugs):
                ent = entities.get(slug)
                if ent and ent.get("status", "active") == "active":
                    retracted_entities.append(slug)
                    if not dry_run:
                        ent["status"] = "retracted"

        # ── Class L: internal-pipeline-vocabulary entities (2026-07-09) ──
        # The finance/anomaly pipeline (and finance-discussion extraction)
        # minted its OWN internal vocabulary as world-knowledge nodes:
        # "anomaly-flag", "foreign-currency-transaction", "new-receipt-ingest".
        # These are process artifacts, never facts about the user's world.
        # Retract the node + every touching edge — which CASCADES away the
        # category-error edges (org example_of foreign-currency-transaction,
        # merchant related_to anomaly-flag) for free. Type-scoped to
        # thing/concept/event/task + system/inferred authority so legit
        # `skill`/`ai_agent` registry nodes (KB Ingest, fact-checker) and any
        # user-explicit fact SURVIVE. Vocabulary is junk-patterns.yaml (Rule 12).
        _sweep_patterns = _load_junk_patterns(self._skill_loader)
        pipeline_vocab = _sweep_patterns.get("pipeline_vocabulary", frozenset())
        _pv_types = {"thing", "concept", "event", "task"}
        if pipeline_vocab:
            _pv_done = set(retracted_entities)
            pv_slugs: set[str] = set()
            for slug, ent in list(entities.items()):
                if ent.get("status", "active") != "active":
                    continue
                if slug in _pv_done:
                    continue
                if ent.get("entity_type") not in _pv_types:
                    continue
                if ent.get("authority") not in ("system", "inferred"):
                    continue
                name = (ent.get("canonical_name", "") or "").strip().lower()
                if name in pipeline_vocab or slug in pipeline_vocab:
                    pv_slugs.add(slug)
            if pv_slugs:
                for t in self._triples:
                    if t.get("status") != "active":
                        continue
                    if (
                        str(t.get("subject", "")) in pv_slugs
                        or str(t.get("object", "")) in pv_slugs
                    ):
                        _retract(t)
                        by_class["pipeline_vocab"] += 1
                for slug in sorted(pv_slugs):
                    ent = entities.get(slug)
                    if ent and ent.get("status", "active") == "active":
                        retracted_entities.append(slug)
                        if not dry_run:
                            ent["status"] = "retracted"

        # ── Class M: two-organization merge entities (2026-07-09) ──
        # Receipt/shopping-list extraction glued two separate merchants into
        # one node ("Plantagen and Bauhaus", "items from Bauhaus and Plantagen").
        # Split the slug on a conjunction token and retract ONLY when the name
        # contains >= 2 DISTINCT active `organization` halves (matched as a whole
        # segment or a segment's TRAILING component) — the high-precision signal
        # that separates a merge artifact from a legitimate compound name.
        # "National Institute of Standards and Technology", "Marks and Spencer",
        # "microsoft-and-google-rivalry" (google is a leading, not trailing,
        # component) have < 2 org halves and are KEPT. Vocabulary is
        # junk-patterns.yaml conjunction_tokens (Rule 12).
        conj_tokens = _sweep_patterns.get("conjunction_tokens", frozenset())
        markers = [f"-{tok}-" for tok in conj_tokens if tok.isalpha() and tok]
        if markers:
            active_org_slugs = {
                s
                for s, e in entities.items()
                if e.get("status", "active") == "active"
                and e.get("entity_type") == "organization"
                and len(s) >= 4
            }
            _om_done = set(retracted_entities)
            merge_slugs: set[str] = set()
            for slug, ent in list(entities.items()):
                if ent.get("status", "active") != "active":
                    continue
                if slug in _om_done:
                    continue
                if not any(m in slug for m in markers):
                    continue
                segs = [slug]
                for m in markers:
                    nxt: list[str] = []
                    for s in segs:
                        nxt.extend(s.split(m))
                    segs = nxt
                found: set[str] = set()
                for seg in segs:
                    for org in active_org_slugs:
                        if org == slug:
                            continue
                        if seg == org or seg.endswith("-" + org):
                            found.add(org)
                if len(found) >= 2:
                    merge_slugs.add(slug)
            if merge_slugs:
                for t in self._triples:
                    if t.get("status") != "active":
                        continue
                    if (
                        str(t.get("subject", "")) in merge_slugs
                        or str(t.get("object", "")) in merge_slugs
                    ):
                        _retract(t)
                        by_class["org_merge"] += 1
                for slug in sorted(merge_slugs):
                    ent = entities.get(slug)
                    if ent and ent.get("status", "active") == "active":
                        retracted_entities.append(slug)
                        if not dry_run:
                            ent["status"] = "retracted"

        result = {
            "dry_run": dry_run,
            "edges_retracted": len(retracted_ids),
            "by_class": by_class,
            "entities_renamed": len(renamed),
            "name_collisions_skipped": len(name_collisions),
            "entities_retracted": len(retracted_entities),
            "audit_path": "",
        }

        if not dry_run and (retracted_ids or renamed or retracted_entities):
            # Persist the mutations first, then the reversal artifact.
            try:
                if renamed:
                    reg._rebuild_indexes()
                # Direct _entities mutation (status flips + canonical_name
                # rewrites) bypasses the registry's add()-driven dirty flag,
                # so reg.save() (guarded by `if not self._dirty: return`)
                # would no-op. Set it explicitly or the entity changes never
                # reach disk (caught 2026-06-03: 739 retractions lost this way).
                if renamed or retracted_entities:
                    reg._dirty = True
                self._dirty = True
                self.save(force=True)
                reg.save()
            except Exception:
                log.exception("sweep_junk: persistence failed")
            audit = {
                "swept_at": now,
                "retracted_triple_ids": retracted_ids,
                "by_class": by_class,
                "renamed_entities": renamed,
                "name_collisions_skipped": name_collisions,
                "retracted_entities": retracted_entities,
            }
            audit_path = f"memory/graph/sweep-audit-{now.replace(':', '').replace('-', '')}.json"
            try:
                self._writer.write(
                    audit_path,
                    json.dumps(audit, ensure_ascii=False, indent=2),
                    trust_reason="graph_sweep",
                )
                result["audit_path"] = audit_path
            except Exception:
                log.exception("sweep_junk: audit artifact write failed")

        return result

    def unsweep_junk(self, audit_path: str) -> dict:
        """Reverse a prior :meth:`sweep_junk` from its audit artifact.

        Flips retracted triples back to ``active``/``believed`` and restores
        renamed entities' original ``canonical_name``. Idempotent-ish: a
        triple/entity already in the target state is left as-is.
        """
        # Read the raw JSON directly from the resolved path — NOT via
        # self._vault.read(), which returns a frontmatter-parsed VaultDocument.
        # Mirrors how the graph loads triples.json (resolve → read_text).
        raw = None
        try:
            if self._vault:
                p = (
                    self._vault.paths.resolve(audit_path)
                    if self._vault.paths
                    else self._vault._vault_dir / audit_path
                )
                raw = p.read_text(encoding="utf-8") if p and p.exists() else None
        except Exception:
            raw = None
        if not raw:
            return {"restored_edges": 0, "restored_entities": 0, "error": "audit_not_found"}
        try:
            audit = json.loads(raw)
        except Exception:
            return {"restored_edges": 0, "restored_entities": 0, "error": "audit_unreadable"}

        ids = set(audit.get("retracted_triple_ids", []))
        restored_edges = 0
        for t in self._triples:
            if t.get("id") in ids and t.get("status") == "retracted":
                t["status"] = "active"
                t["epistemic_status"] = "believed"
                t.pop("t_expired", None)
                restored_edges += 1

        reg = self._registry
        entities = getattr(reg, "_entities", {}) or {}
        restored_entities = 0
        for rec in audit.get("renamed_entities", []):
            slug = rec.get("slug")
            old = rec.get("old")
            ent = entities.get(slug)
            if ent and old and ent.get("canonical_name") != old:
                ent["canonical_name"] = old
                restored_entities += 1

        # Restore class-E orphan-entity retractions (status flip back to active).
        restored_orphans = 0
        for slug in audit.get("retracted_entities", []):
            ent = entities.get(slug)
            if ent and ent.get("status") == "retracted":
                ent["status"] = "active"
                restored_orphans += 1

        if restored_edges or restored_entities or restored_orphans:
            try:
                if restored_entities:
                    reg._rebuild_indexes()
                # Direct _entities mutation needs the dirty flag set or
                # reg.save() no-ops (see sweep_junk note).
                if restored_entities or restored_orphans:
                    reg._dirty = True
                self._dirty = True
                self.save(force=True)
                reg.save()
            except Exception:
                log.exception("unsweep_junk: persistence failed")

        return {
            "restored_edges": restored_edges,
            "restored_entities": restored_entities,
            "restored_orphans": restored_orphans,
        }

    # ── Chat-mention structural fix (2026-06-11) ─────────────────────────
    # Chat used to emit one `(chat:<conv_id>, references, entity)` triple
    # per (conversation, entity) pair — one document node per conversation,
    # unbounded growth over years. The MentionIndexer now records chat
    # mentions as per-entity AGGREGATES (see EntityRegistry.
    # record_aggregated_mention). The two methods below close the legacy
    # side: migrate folds existing chat-reference rows into aggregates and
    # HARD-DELETES them (the conversations DB remains the ground truth —
    # this graph data is derived and re-derivable), and the retention
    # service uses hard_delete_triples to expire decayed chat-derived rows.

    def hard_delete_triples(self, triple_ids, *, persist: bool = True) -> int:
        """Permanently remove triples by id. Returns the number removed.

        DELIBERATE exception to the "marked, never deleted" epistemics
        rule, scoped to derived chat noise whose ground truth (the
        conversations DB / vault files) still exists. Callers MUST write
        an audit artifact describing what was deleted (the migration and
        the retention service both do).

        Rebuilds the dedup index + TripleIndex (both hold positional
        references) and invalidates query caches via the ``_dirty``
        setter. ``persist=False`` lets callers batch several mutations
        into one save.
        """
        ids = {i for i in triple_ids if i is not None}
        if not ids:
            return 0
        before = len(self._triples)
        # isinstance guard: only well-formed rows are deletable; malformed
        # entries (corrupt load residue) are preserved untouched — cleaning
        # them is not this primitive's job.
        self._triples = [
            t for t in self._triples
            if not (isinstance(t, dict) and t.get("id") in ids)
        ]
        deleted = before - len(self._triples)
        if deleted == 0:
            return 0
        # Positional indexes are invalidated by the removal — rebuild both
        # (same shape as _load_graph_data).
        self._dedup_index.clear()
        for idx, t in enumerate(self._triples):
            if isinstance(t, dict) and t.get("status") == "active":
                key = (t["subject"], t["predicate"], t.get("object") or t.get("object_literal"))
                self._dedup_index[key] = idx
        self._index.rebuild(self._triples)
        self._dirty = True  # also invalidates query caches via the setter
        if persist:
            self.save(force=True)
        return deleted

    def prune_infrastructure_entities(self) -> dict:
        """One-shot cleanup of infrastructure entities that were registered as
        knowledge before the blocklist chokepoint existed ("KB main", "wiki",
        …). Removes: their triples (hard-delete — operational noise, ground
        truth still lives in the source reports), their combined-graph nodes
        (both canonical-name and slug keyed), and their registry entries.
        Idempotent — a clean graph is a no-op, so it runs at every boot.
        Returns ``{entities, triples, nodes}`` removal counts. Never raises.
        """
        try:
            infra = _load_memory_policy()["infra_blocklist"]
            if not infra or self._registry is None:
                return {"entities": 0, "triples": 0, "nodes": 0}
            doomed: list[tuple[str, str]] = []  # (slug, canonical_name)
            for ent in self._registry.list_all():
                name = (ent.get("canonical_name") or ent.get("name") or "").strip().lower()
                if name in infra:
                    doomed.append((ent.get("slug", ""), ent.get("canonical_name") or ""))
            if not doomed:
                return {"entities": 0, "triples": 0, "nodes": 0}
            slugs = {s for s, _ in doomed if s}
            names = {n for _, n in doomed if n}
            # 1. Triples touching the infra entity (as subject or object).
            tids = [
                t.get("id")
                for t in self._triples
                if isinstance(t, dict)
                and (t.get("subject") in slugs or t.get("object") in slugs)
                and t.get("id") is not None
            ]
            removed_triples = self.hard_delete_triples(tids, persist=False) if tids else 0
            # 2. Combined + wikilink graph nodes (keyed by canonical name or slug).
            removed_nodes = 0
            for key in names | slugs:
                for g in (self._graph, self._wikilink_graph):
                    try:
                        if g is not None and g.has_node(key):
                            g.remove_node(key)
                            removed_nodes += 1
                    except Exception:
                        log.debug("infra prune: node removal failed for %s", key, exc_info=True)
                self._node_sources.pop(key, None)
            # 3. Registry entries.
            removed_entities = 0
            for slug, _ in doomed:
                if slug and self._registry.remove_entity(slug):
                    removed_entities += 1
            self.save(force=True)
            self.invalidate_query_caches()
            self.invalidate_stats_cache()
            log.info(
                "infra prune: removed %d entities, %d triples, %d graph nodes",
                removed_entities, removed_triples, removed_nodes,
            )
            return {"entities": removed_entities, "triples": removed_triples, "nodes": removed_nodes}
        except Exception:
            log.debug("prune_infrastructure_entities failed (non-fatal)", exc_info=True)
            return {"entities": 0, "triples": 0, "nodes": 0}

    def delete_orphan_chat_entities(self) -> list[str]:
        """Delete registry entities for chat conversations that no longer
        participate in any triple.

        Chat document nodes are recognized by ``canonical_name`` starting
        with ``"chat:"`` (the raw source key the MentionIndexer used to
        register them — slugs are not reliable because a real entity like
        "Chat GPT" slugifies to ``chat-gpt``). Entities still referenced
        by ANY remaining triple are kept. Returns the deleted slugs;
        caller persists. Also drops the nodes from the in-memory rendered
        projections so the graph view clears without a full rebuild.
        """
        reg = self._registry
        entities = getattr(reg, "_entities", {}) or {}
        chat_slugs = {
            slug
            for slug, ent in entities.items()
            if isinstance(ent, dict)
            and str(ent.get("canonical_name") or "").startswith("chat:")
        }
        if not chat_slugs:
            return []
        referenced: set[str] = set()
        for t in self._triples:
            s = t.get("subject")
            o = t.get("object")
            if s in chat_slugs:
                referenced.add(s)
            if o in chat_slugs:
                referenced.add(o)
        deleted: list[str] = []
        for slug in sorted(chat_slugs - referenced):
            ent = entities.pop(slug, None)
            if ent is None:
                continue
            deleted.append(slug)
            # Best-effort: clear the node from the rendered projections so
            # the graph view reflects the deletion this boot (the next
            # build() would do it anyway).
            name = str(ent.get("canonical_name") or slug)
            for g in (self._graph, self._spo_graph, self._wikilink_graph):
                try:
                    if g is not None and g.has_node(name):
                        g.remove_node(name)
                except Exception:  # noqa: BLE001
                    pass
        if deleted:
            try:
                reg._rebuild_indexes()  # noqa: SLF001
            except Exception:  # noqa: BLE001
                log.debug("delete_orphan_chat_entities: index rebuild failed", exc_info=True)
            # Direct _entities mutation bypasses the add()-driven dirty
            # flag — set it explicitly or reg.save() no-ops (same lesson
            # as sweep_junk, 2026-06-03).
            reg._dirty = True  # noqa: SLF001
        return deleted

    def migrate_chat_mentions_to_aggregates(self, *, dry_run: bool = False) -> dict:
        """One-shot fold of legacy per-conversation chat-mention triples
        into per-entity aggregates, then hard-delete the rows + orphaned
        ``chat:<conv_id>`` document entities.

        Idempotent by data: a second run finds no chat-reference triples
        and no orphan chat entities → fast no-op. Runs at boot (after the
        graph build) from main.py; safe to invoke repeatedly.

        Fold semantics: each legacy triple contributes
        ``encounter_count + 1`` mention events (first add + re-encounters)
        to the mentioned entity's aggregate, with the conversation's raw
        source key, latest snippet, and last-encountered timestamp
        preserved in the bounded recent-source list.

        Writes an audit artifact to
        ``memory/graph/chat-mention-migration-<ts>.json`` on apply.
        """
        now = _now_iso()
        reg = self._registry
        entities = getattr(reg, "_entities", {}) or {}
        chat_slugs = {
            slug
            for slug, ent in entities.items()
            if isinstance(ent, dict)
            and str(ent.get("canonical_name") or "").startswith("chat:")
        }

        # Candidate rows: `references` edges from a chat conversation node.
        # The subject-in-chat_slugs check is the canonical detector; the
        # situational-context fallback catches rows whose registry entity
        # was lost (corruption / partial sweeps).
        candidates: list[dict] = []
        for t in self._triples:
            if t.get("predicate") != "references":
                continue
            subj = str(t.get("subject") or "")
            if subj in chat_slugs:
                candidates.append(t)
                continue
            sc = t.get("situational_context") or {}
            if (
                isinstance(sc, dict)
                and sc.get("context_type") == "chat"
                and subj.startswith("chat-")
            ):
                candidates.append(t)

        result = {
            "dry_run": dry_run,
            "triples_found": len(candidates),
            "aggregates_folded": 0,
            "triples_deleted": 0,
            "entities_deleted": 0,
            "audit_path": "",
        }
        if not candidates and not chat_slugs:
            return result
        if dry_run:
            result["entities_deleted"] = len(chat_slugs)
            return result

        # Recent-source cap comes from the scan config so migration and
        # live recording agree. Lazy import — mention_scanner has no
        # dependency on this module, so no cycle.
        recent_cap = 5
        try:
            from agntspace.memory.mention_scanner import resolve_scan_config
            recent_cap = int(
                resolve_scan_config(self._skill_loader).get("aggregate_recent_cap", 5)
            )
        except Exception:  # noqa: BLE001
            pass

        folded = 0
        folded_detail: list[dict] = []
        delete_ids: list = []
        for t in candidates:
            delete_ids.append(t.get("id"))
            obj_slug = t.get("object")
            if not obj_slug:
                continue
            subj = str(t.get("subject") or "")
            subj_ent = entities.get(subj) or {}
            source_key = str(subj_ent.get("canonical_name") or "")
            if not source_key.startswith("chat:"):
                # Registry entity lost — reconstruct the raw key from the slug.
                source_key = "chat:" + subj[len("chat-"):] if subj.startswith("chat-") else subj
            sc = t.get("situational_context") or {}
            if not isinstance(sc, dict):
                sc = {}
            count = int(t.get("encounter_count", 0) or 0) + 1
            when = (
                t.get("last_encountered")
                or sc.get("when")
                or t.get("source_date")
                or t.get("t_created")
                or None
            )
            try:
                ok = reg.record_aggregated_mention(
                    str(obj_slug),
                    context_type=str(sc.get("context_type") or "chat"),
                    source_key=source_key,
                    snippet=str(sc.get("snippet") or ""),
                    matched_text=str(sc.get("matched_text") or ""),
                    when=str(when) if when else None,
                    count=count,
                    recent_cap=recent_cap,
                )
            except Exception:  # noqa: BLE001
                log.debug("migrate_chat_mentions: fold failed for %s", obj_slug, exc_info=True)
                continue
            if ok:
                folded += 1
                if len(folded_detail) < 2000:  # bound the audit file size
                    folded_detail.append({
                        "triple_id": t.get("id"),
                        "entity": obj_slug,
                        "source": source_key,
                        "count": count,
                    })

        deleted = self.hard_delete_triples(delete_ids, persist=False)
        deleted_entities = self.delete_orphan_chat_entities()

        result["aggregates_folded"] = folded
        result["triples_deleted"] = deleted
        result["entities_deleted"] = len(deleted_entities)

        if deleted or deleted_entities or folded:
            try:
                self._dirty = True
                self.save(force=True)
                reg.save()
            except Exception:  # noqa: BLE001
                log.exception("migrate_chat_mentions: persistence failed")
            audit = {
                "migrated_at": now,
                "triples_found": len(candidates),
                "aggregates_folded": folded,
                "triples_deleted": deleted,
                "deleted_triple_ids": [i for i in delete_ids if i is not None],
                "deleted_entity_slugs": deleted_entities,
                "folded_detail_truncated": len(folded_detail) < folded,
                "folded_detail": folded_detail,
                "note": (
                    "Legacy per-conversation chat-mention triples folded into "
                    "entity.aggregated_mentions and hard-deleted. Ground truth "
                    "remains in the conversations DB; this graph data is derived."
                ),
            }
            audit_path = (
                "memory/graph/chat-mention-migration-"
                f"{now.replace(':', '').replace('-', '')}.json"
            )
            try:
                if self._writer:
                    self._writer.write(
                        audit_path,
                        json.dumps(audit, ensure_ascii=False, indent=2),
                        trust_reason="graph_migration",
                    )
                    result["audit_path"] = audit_path
            except Exception:  # noqa: BLE001
                log.exception("migrate_chat_mentions: audit artifact write failed")
            if hasattr(self, "_activity") and self._activity:
                try:
                    self._activity.log(
                        "knowledge", "chat_mentions_migrated",
                        f"Folded {folded} chat-mention triple(s) into per-entity "
                        f"aggregates; removed {len(deleted_entities)} conversation node(s)",
                        importance="medium",
                        details={k: v for k, v in result.items() if k != "dry_run"},
                    )
                except Exception:  # noqa: BLE001
                    pass

        return result

    def _retract_file_contributions(self, file_path: str) -> int:
        """Retract the triples a now-deleted file contributed.

        For every active triple where ``file_path`` is in ``source_files``:

        - Remove ``file_path`` from ``source_files``.
        - If ``source_files`` is now empty AND the triple's authority is
          ``"system"`` (file-derived, not user-confirmed) AND its
          predicate is NOT a structural one (``has_goal`` / ``works_on``
          / ``part_of`` / ``uses`` / ``assigned_to``): mark the triple
          ``status="retracted"``, ``epistemic_status="retracted"``,
          ``t_expired=now``.
        - If ``source_files`` is empty but authority is ``"explicit"``,
          leave the triple alone — the user said it once and Phase 5 is
          deliberately conservative about retracting user assertions
          (the file might come back via a git checkout / restore).

        **Composition with ``_overlay_structural_triples``** (Phase 5
        documentation): structural predicates are deliberately skipped
        here because the structural overlay runs its own retraction
        pass at the end of every ``build()``. The overlay walks the
        live project / goal / task / agent files; any structural triple
        whose source file did NOT get touched in the overlay pass is
        retracted there with full justification cascade. Letting this
        method also retract them would (a) double-write ``t_expired``
        and (b) potentially mis-order the cascade. The two paths
        compose by exclusion: this method handles non-structural
        predicates, the overlay handles structural ones.

        Phase 5 also downgrades the ``decay_condition`` of any registry
        entity that lost its only file source from ``"never"`` (file-
        backed) to ``"when:unaccessed:30d"`` so it gets swept later if
        unused. The conservative default (don't auto-purge) protects
        against losing accumulated aliases on git checkouts / file
        moves.

        Also removes the file_node from the wiki-link graph and combined
        graph (via ``_clear_file_state``), so a later
        ``_overlay_spo_edges`` pass doesn't accumulate ghost edges.

        Returns the number of triples retracted (excluding cascade —
        that runs in ``_overlay_structural_triples`` for structural
        predicates, and in Phase 5+ for non-structural).
        """
        structural_predicates = {"has_goal", "works_on", "part_of", "uses", "assigned_to"}
        now = _now_iso()
        retracted = 0

        for triple in self._triples:
            if triple.get("status") != "active":
                continue
            sources = triple.get("source_files") or []
            if file_path not in sources:
                continue
            new_sources = [s for s in sources if s != file_path]
            triple["source_files"] = new_sources
            self._dirty = True

            if new_sources:
                # Other files still source this triple — leave it active.
                continue

            authority = triple.get("authority", "")
            predicate = triple.get("predicate", "")
            if authority == "explicit":
                # User said it once. Phase 5 will decide whether to downgrade.
                continue
            if predicate in structural_predicates:
                # _overlay_structural_triples handles this on its own pass.
                continue

            triple["status"] = "retracted"
            triple["epistemic_status"] = "retracted"
            triple["last_verified"] = now
            triple["t_expired"] = now  # Phase 7 bi-temporal
            self._refresh_indexed_fields(triple)  # P2.6: status + epistemic_status changed
            retracted += 1

        # Phase 5: capture which entities this file contributed BEFORE we
        # clear them — _clear_file_state drops _article_entities[path] so
        # the slugs would be inaccessible after the call. We need them to
        # decide which registry entities just lost their only source.
        prior_slugs = set(self._article_entities.get(file_path, set()))

        # Phase 4: route graph + wikilink_index cleanup through the shared
        # helper. _clear_file_state drops the file_node from both graphs,
        # cleans the reverse index, drops _article_entities[path], and
        # drops _wikilink_index[path] (setting the dirty flag so the next
        # save() persists the updated snapshot). _article_triples cleanup
        # stays here — it's a deletion-specific concern that doesn't
        # apply to the modified-file path.
        self._clear_file_state(file_path)
        self._article_triples.pop(file_path, None)

        # Phase 5: entities that lost their only file source get their
        # decay_condition downgraded from "never" (file-backed, immortal)
        # to "when:unaccessed:30d" (sweeps if unused). Conservative — we
        # don't auto-purge because the user might have accumulated aliases
        # on this entity that would be lost on git checkouts / file moves.
        # If the file comes back, the next scan re-registers the entity
        # with decay_condition="never" and the downgrade is reversed.
        for slug in prior_slugs:
            canonical = self._registry.get_name(slug)
            if not canonical:
                continue
            # Still has other file sources? Leave it alone.
            if canonical in self._node_sources and self._node_sources[canonical]:
                continue
            entity = self._registry.entities.get(slug)
            if entity and entity.get("decay_condition") == "never":
                entity["decay_condition"] = "when:unaccessed:30d"
                self._registry._dirty = True  # noqa: SLF001 — intentional internal mutation

        return retracted

    def _add_file_to_graphs(
        self,
        relative: str,
        label: str,
        entity_type: str,
        raw_links: list[str],
    ) -> tuple[int, set[str]]:
        """Add a file's nodes + edges to wiki-link + combined graphs.

        Phase 4 — pure projection function shared between two callers:

        - ``_scan_files_full`` calls it after reading a file from disk and
          parsing wikilinks.
        - ``_project_wikilink_index`` calls it during incremental boot to
          replay the cached snapshot WITHOUT re-reading the file.

        ``raw_links`` is the list of contents-inside-``[[...]]`` strings
        BEFORE registry resolution. Resolution happens here against the
        current registry, so newly-registered entities show up on the
        next call even for cached entries.

        Returns ``(edges_created, article_slugs)``. ``article_slugs`` is
        the set of registry slugs successfully resolved from the link
        text — used by the caller to populate ``_article_entities``.
        """
        edges_created = 0
        file_node = relative

        # Temporal-digest documents (daily memory, journal, EOD reports, weekly/
        # monthly summaries, pending memory-updates) are time-organized
        # aggregators — they co-mention EVERYTHING that happened in a window, so
        # their wikilink co-occurrence is noise, not a relationship (2026-07-09
        # hairball audit: 54 of Plantagen's 70 co-mention partners — news-ai,
        # Gröna Lund, the user's GPU — came ONLY from daily memory files). Such a
        # file contributes NO file node, NO `mentions` edge, and NO co-mention
        # clique. Entities it references keep their nodes via their own topical
        # sources (wiki pages, SPO triples); an entity that exists ONLY in
        # digests has no real relationships and correctly drops out of the view.
        # Prefixes are user-tunable in graph-scan.yaml (Rule 12).
        if _is_digest_source(relative, _load_memory_policy()["digest_source_prefixes"]):
            return 0, set()

        # An entity's OWN auto-generated wiki page (wiki/entities/…) is a HUB
        # centered on ONE subject: its wikilinks are either SPO facts (already
        # triples) or embedded "From memory" digest snippets ([[merchant]] |
        # [[merchant]] rows, a contact page listing every agent) — never peer
        # relationships. Left in, its file node (labelled like the entity) +
        # mentions/co-mention edges re-launder the digest noise the source-file
        # exclusion just removed. So it contributes NO node and NO edge to the
        # graph — BUT we still resolve its wikilinks into the article→entities
        # index so triples cross-reference to the article (get_article_triples).
        # arch:deterministic — a vault-layout path shape.
        if "/wiki/entities/" in relative.lower():
            _pol = _load_memory_policy()
            _block = _pol["link_blocklist"] | _pol["infra_blocklist"]
            hub_slugs: set[str] = set()
            for link in raw_links:
                link = link.strip()
                if not link or link.lower() in _block:
                    continue
                if is_junk_entity_name(link, skill_loader=self._skill_loader):
                    continue
                slug = self._registry.resolve(link)
                if slug:
                    hub_slugs.add(slug)
            if hub_slugs and "/wiki/" in relative:
                self._article_entities[relative] = hub_slugs
            return 0, hub_slugs

        # No-links path: file becomes a node only when it represents a
        # typed entity (project / goal / agent / skill / etc).
        # A file whose display name (title) is itself junk-shaped — a
        # date-titled document, a {template}, a path — must not become an
        # entity node either (2026-07-06 audit).
        _label_is_junk = is_junk_entity_name(label, skill_loader=self._skill_loader)

        if not raw_links:
            if entity_type:
                self._wikilink_graph.add_node(file_node, type="file", label=label, entity_type=entity_type)
                self._graph.add_node(file_node, type="file", label=label, entity_type=entity_type)
                if entity_type not in ("source_summary", "synthesis", "decision_record") and not _label_is_junk:
                    display_name = label
                    if not self._graph.has_node(display_name):
                        self._graph.add_node(display_name, type="entity", label=display_name, entity_type=entity_type)
                    elif not self._graph.nodes[display_name].get("entity_type"):
                        self._graph.nodes[display_name]["entity_type"] = entity_type
            return edges_created, set()

        # Has wikilinks — file becomes a node, plus its display-name entity
        # if the file is itself a typed entity page.
        self._wikilink_graph.add_node(file_node, type="file", label=label, entity_type=entity_type)
        self._graph.add_node(file_node, type="file", label=label, entity_type=entity_type)

        if entity_type and entity_type not in ("source_summary", "synthesis", "decision_record") and not _label_is_junk:
            display_name = label
            if not self._graph.has_node(display_name):
                self._graph.add_node(display_name, type="entity", label=display_name, entity_type=entity_type)
            elif not self._graph.nodes[display_name].get("entity_type"):
                self._graph.nodes[display_name]["entity_type"] = entity_type

        article_slugs: set[str] = set()
        _policy = _load_memory_policy()
        # Union: structural section labels (link_blocklist) + the system's own
        # container names (infra_blocklist) — neither becomes a node or edge.
        blocklist = _policy["link_blocklist"] | _policy["infra_blocklist"]

        # Drop junk-shaped wikilink targets (dates, amounts, {templates},
        # file-paths, …) BEFORE they can become graph nodes (2026-07-06
        # epistemic audit). The co-mention builder below adds RAW link text as
        # node ids via ``add_edge``, which auto-creates nodes bypassing registry
        # resolution AND the write gate — the path that kept re-deriving
        # ``[[2020-05-26]]`` / ``[[{title}]]`` / ``[[Today]]`` as graph nodes on
        # every build even after sweep_junk retracted them. Filtering here is
        # the durable fix: a junk wikilink target creates neither a mentions
        # edge, a co-mention edge, nor a node. Uses the SAME classifier as the
        # write gate, so the graph view and the write path can never disagree.
        raw_links = [
            l for l in raw_links
            if l.strip()
            and l.strip().lower() not in blocklist
            and not is_junk_entity_name(l.strip(), skill_loader=self._skill_loader)
        ]

        for link in raw_links:
            link = link.strip()
            if not link or link.lower() in blocklist:
                continue
            slug = self._registry.resolve(link)
            if not slug:
                # Unresolved wikilink — skip phantom node creation. Phase 4
                # re-runs this projection on every load, so a future
                # registry update will pick it up without re-reading the
                # source file.
                continue
            canonical = self._registry.get_name(slug) or link
            node_id = canonical
            article_slugs.add(slug)
            node_etype = self._registry.entities.get(slug, {}).get("entity_type", "")

            if not self._wikilink_graph.has_node(node_id):
                self._wikilink_graph.add_node(node_id, type="entity", label=node_id, entity_type=node_etype)
            if not self._graph.has_node(node_id):
                self._graph.add_node(node_id, type="entity", label=node_id, entity_type=node_etype)
            elif node_etype and not self._graph.nodes[node_id].get("entity_type"):
                self._graph.nodes[node_id]["entity_type"] = node_etype

            if node_id not in self._node_sources:
                self._node_sources[node_id] = set()
            self._node_sources[node_id].add(file_node)

            if not self._wikilink_graph.has_edge(file_node, node_id):
                self._wikilink_graph.add_edge(file_node, node_id, relation="mentions")
                self._graph.add_edge(file_node, node_id, relation="mentions")
                edges_created += 1

        # Co-mention edges (wiki-link graph only, NOT in SPO). Skip on
        # index files (catalogs that mention dozens of unrelated things)
        # and on files with too many links (60+ links → 1800+ pairs).
        basename = relative.rsplit("/", 1)[-1].lower()
        is_index = basename in (".index.md", ".concepts.md", "_catalog.md") or "/.archives/" in relative
        # NB: wiki/entities/ hub pages already returned early above (no node, no
        # mentions, no co-mention) — they never reach this clique builder.
        if not is_index and len(raw_links) <= 50:
            for i, link_a in enumerate(raw_links):
                for link_b in raw_links[i + 1:]:
                    a, b = link_a.strip(), link_b.strip()
                    if a and b and a != b and a.lower() not in blocklist and b.lower() not in blocklist:
                        if not self._wikilink_graph.has_edge(a, b):
                            self._wikilink_graph.add_edge(a, b, relation="co-mentioned")
                            edges_created += 1
                        if not self._graph.has_edge(a, b):
                            self._graph.add_edge(a, b, relation="co-mentioned")

        # Article-level entity index — used by _cross_reference_triples to
        # link triples to wiki articles that mention their entities.
        if article_slugs and "/wiki/" in relative:
            self._article_entities[relative] = article_slugs

        return edges_created, article_slugs

    def _clear_file_state(self, relative: str) -> None:
        """Remove a file's graph-state contributions before re-scan / deletion.

        Phase 4 — idempotent helper used by:

        - ``_scan_files_full`` at the top of every per-file body. In
          full-rebuild mode this is a no-op (graph was just cleared); in
          incremental mode it cleans up stale state for modified files
          before re-projection adds the new state.
        - ``_retract_file_contributions`` for deleted files (then the
          caller goes further and retracts the file's triples).

        Does NOT touch triples. Triple retraction is a separate concern
        owned by ``_retract_file_contributions``.
        """
        prior_slugs = set(self._article_entities.get(relative, set()))

        if self._wikilink_graph.has_node(relative):
            self._wikilink_graph.remove_node(relative)
        if self._graph.has_node(relative):
            self._graph.remove_node(relative)

        # Clean the reverse index: this file no longer sources any entity.
        for slug in prior_slugs:
            canonical = self._registry.get_name(slug)
            if canonical and canonical in self._node_sources:
                self._node_sources[canonical].discard(relative)
                if not self._node_sources[canonical]:
                    del self._node_sources[canonical]

        self._article_entities.pop(relative, None)
        if relative in self._wikilink_index:
            del self._wikilink_index[relative]
            self._wikilink_index_dirty = True

    def _project_wikilink_index(self) -> int:
        """Replay the cached wiki-link snapshot onto the in-memory graphs.

        Phase 4 — called by the incremental branch of ``build()`` to
        populate file_nodes / entity_nodes / edges for every cached file
        WITHOUT re-reading from disk. Re-resolves raw link text against
        the current registry on every call, so newly-registered entities
        get picked up automatically.

        Returns the number of edges added.

        Performance guard (added 2026-04-25):
          Resolving every wikilink in every cached file means O(files ×
          links_per_file) calls to ``registry.resolve``. On a 2600-file
          / 7000-entity vault that's ~132K calls, and Tier 4
          SequenceMatcher fallback iterates ALL entities × name_length²
          per call — billions of operations, CPU pinned, no progress.
          Disable fuzzy matching for the duration of the projection:
          Tiers 1+2 (exact slug, alias index) are O(1) and handle every
          link that was successfully resolved in the original scan,
          which is all the projection cares about. New unresolved links
          will be picked up by the per-file scan that follows.
        """
        prior_fuzzy_disabled = self._registry._fuzzy_disabled  # noqa: SLF001
        prior_embed_disabled = self._registry._embedding_disabled  # noqa: SLF001
        self._registry._fuzzy_disabled = True  # noqa: SLF001
        self._registry._embedding_disabled = True  # noqa: SLF001
        try:
            edges_created = 0
            n_files = len(self._wikilink_index)
            log_every = max(500, n_files // 5)  # 5 progress checkpoints minimum
            processed = 0
            for relative, entry in self._wikilink_index.items():
                processed += 1
                if processed % log_every == 0:
                    log.info("[build-trace] _project_wikilink_index: %d/%d files projected (edges=%d)",
                             processed, n_files, edges_created)
                # Foreground-first GIL yield to keep the asyncio loop ticking
                # while this CPU-bound projection runs in the graph_executor
                # pool. Without this, a 1009-file vault wedges the loop for
                # 100+ seconds on every boot (incremental path STILL rebuilds
                # the projected graph from scratch).
                self._gil_yield(processed)
                if not isinstance(entry, dict):
                    continue
                label = entry.get("label") or relative.rsplit("/", 1)[-1]
                entity_type = entry.get("entity_type", "") or ""
                raw_links = entry.get("wiki_links") or []
                if not isinstance(raw_links, list):
                    continue
                edges, _slugs = self._add_file_to_graphs(
                    relative, label, entity_type, [str(link) for link in raw_links],
                )
                edges_created += edges
            return edges_created
        finally:
            self._registry._fuzzy_disabled = prior_fuzzy_disabled  # noqa: SLF001
            self._registry._embedding_disabled = prior_embed_disabled  # noqa: SLF001

    def _load_wikilink_index(self) -> None:
        """Load the wiki-link snapshot from disk into ``self._wikilink_index``.

        Fail-soft on every error path (missing file, corrupt JSON, schema
        mismatch, root-not-dict, files-not-dict). The build() caller checks
        ``len(self._wikilink_index)`` to decide whether to project.
        """
        if not self._vault:
            return
        try:
            if self._vault.paths is not None:
                path = self._vault.paths.resolve(_WIKILINK_INDEX_PATH)
            else:
                path = self._vault.vault_dir / _WIKILINK_INDEX_PATH
        except Exception:  # pragma: no cover — defensive
            return
        if not path.is_file():
            return
        # 2026-05-13 [build-trace] — segment read vs parse so we can tell
        # disk-bound vs CPU-bound cost. On Windows + 1021 entries the
        # parse step has historically been the surprise cost.
        _t_read = time.monotonic()
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            log.warning("WikilinkIndex: cannot read %s", path)
            return
        _read_elapsed = time.monotonic() - _t_read
        if not raw.strip():
            return
        _t_parse = time.monotonic()
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            log.warning("WikilinkIndex: %s is corrupted (%s) — discarding", path, exc)
            return
        _parse_elapsed = time.monotonic() - _t_parse
        if not isinstance(payload, dict):
            return
        if payload.get("schema_version") != _WIKILINK_INDEX_SCHEMA_VERSION:
            log.info(
                "WikilinkIndex: schema_version mismatch (stored=%s, expected=%s) — discarding",
                payload.get("schema_version"), _WIKILINK_INDEX_SCHEMA_VERSION,
            )
            return
        files = payload.get("files")
        if not isinstance(files, dict):
            return
        self._wikilink_index = files
        # Loading from disk is NOT a mutation that should re-write the
        # file. Only scan / retract operations set the dirty flag.
        log.info(
            "[build-trace] wikilink_index.read=%.3fs parse=%.3fs entries=%d bytes=%d",
            _read_elapsed,
            _parse_elapsed,
            len(files),
            len(raw),
        )

    def _save_wikilink_index(self) -> None:
        """Atomically persist the wiki-link snapshot if it was mutated.

        No-op when ``_wikilink_index_dirty`` is False. Atomic ``.tmp`` +
        ``Path.replace()`` pattern, ``sort_keys=True`` for git-diff
        readability.
        """
        if not self._vault or not self._wikilink_index_dirty:
            return
        try:
            if self._vault.paths is not None:
                path = self._vault.paths.resolve(_WIKILINK_INDEX_PATH)
            else:
                path = self._vault.vault_dir / _WIKILINK_INDEX_PATH
        except Exception:  # pragma: no cover — defensive
            return

        payload = {
            "schema_version": _WIKILINK_INDEX_SCHEMA_VERSION,
            "files": self._wikilink_index,
        }

        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        try:
            tmp.write_text(
                json.dumps(payload, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            tmp.replace(path)
        except OSError:
            log.exception("WikilinkIndex: failed to write %s", path)
            if tmp.exists():
                try:
                    tmp.unlink()
                except OSError:
                    pass
            return
        self._wikilink_index_dirty = False

    def _scan_files_full(
        self,
        files: list[Path],
        on_progress: Callable[[int, int], None] | None = None,
        *,
        index: BuildIndex | None = None,
        current_paths: dict[str, FileStat] | None = None,
        checkpoint_every: int = 200,
    ) -> tuple[int, set[str]]:
        """Walk filtered markdown files, populate wikilink + combined graph.

        Pure file-scan body extracted from build() (Phase 1 of the incremental-
        build refactor — see tasks/plan-incremental-graph-build.md). No
        behavior change vs. the inlined version: same filters, same node /
        edge creation, same progress callback semantics.

        Returns (edges_created, scanned_paths). scanned_paths is the set of
        relative paths that survived all filters AND read successfully.

        Checkpointing (added 2026-04-25):
          When ``index`` and ``current_paths`` are passed, every successfully
          scanned file is recorded into ``index`` immediately, AND the index
          is flushed to disk every ``checkpoint_every`` files. This means an
          interrupted build (process killed, exception, asyncio.CancelledError)
          leaves a USABLE partial index on disk — next boot loads it, diffs
          against the vault, and only re-processes the files that weren't in
          the checkpoint. The historical bug was that ``index.save()`` only
          ran at the END of a successful build; every interrupted build wrote
          nothing, so the next boot did a fresh full rebuild from scratch.
          This made the architecturally-correct fast path (``Obsidian``-style
          load-and-diff) unreachable in practice. Checkpoint cost is one
          ``json.dumps`` + atomic write per 200 files — milliseconds —
          versus minutes of re-scanning on the next boot if it's missed.
        """
        from agntspace.memory.build_index import (
            FileContribution as _FC,  # local import — avoid module-level cycle
        )
        _SCAN_PREFIXES = (
            "knowledge/", "memory/", "system/identity/", "journal/",
            "system/agents/", "system/skills/", "projects/", "goals/",
        )
        _SKIP_PATTERNS = _GRAPH_SCAN_SKIP_PATTERNS  # arch:deterministic — function-local alias to the module-level constant

        total_files = len(files)
        scanned = 0
        edges_created = 0
        scanned_paths: set[str] = set()

        for file_path in files:
            scanned += 1
            if on_progress and (scanned % 1000 == 0 or scanned == total_files):
                try:
                    on_progress(scanned, total_files)
                except Exception:
                    pass  # broken callback must never break startup

            # Foreground-first GIL yield so the asyncio loop thread can tick
            # while this CPU-bound scan runs in the dedicated graph_executor.
            # Without this, the loop can be starved for minutes on large
            # vaults (255s observed on a 1058-file vault, 2026-05-10).
            self._gil_yield(scanned)

            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            # Only scan wiki articles, memory, identity — not library copies of user files
            if not any(relative.startswith(p) for p in _SCAN_PREFIXES):
                continue
            if any(s in relative for s in _SKIP_PATTERNS) or relative.endswith(".index.md"):
                continue
            # Skip any dot-prefixed path segment (.pytest_cache/, .git/, .venv/, etc.)
            if any(part.startswith(".") for part in relative.split("/") if part):
                continue
            # Skip KB meta/config files — they contain syntax examples, not real content
            basename = relative.rsplit("/", 1)[-1]
            if basename in ("SCHEMA.md", "CONTRACT.md", "log.md", "_index.md", "_concepts.md"):
                continue
            # Skip memory summary archives (summaries/{layer}/{date}.md) — only scan current summaries
            if "memory/summaries/" in relative and relative.count("/") > 2:
                continue

            try:
                doc = self._vault.read(relative)
            except Exception:
                continue

            scanned_paths.add(relative)

            # Checkpoint (added 2026-04-25): record this file in the
            # build index AS we go, and flush every checkpoint_every files.
            # Without this, the only persistence happened at the very end
            # of build() — every interrupted build wrote nothing, so the
            # next boot did a full rebuild from scratch. With it, an
            # interrupted build at file 1500/4396 still leaves 1500
            # entries on disk, and the next boot scans only the remaining
            # ~2900. This is the architecturally-correct fast path that
            # was in the design but unreachable in practice.
            if index is not None and current_paths is not None:
                stat = current_paths.get(relative)
                if stat is not None:
                    try:
                        index.record_processed(relative, stat, _FC())
                    except Exception:
                        pass  # bookkeeping should never break a build
                if checkpoint_every > 0 and (scanned % checkpoint_every == 0):
                    try:
                        index.save()
                    except Exception:
                        # Disk pressure / cloud-sync rename race: skip this
                        # checkpoint, the next one (or end-of-build) will
                        # capture the full state. Better than crashing the
                        # whole build because of a transient FS issue.
                        log.debug("BuildIndex checkpoint failed at %d files (non-fatal)", scanned, exc_info=True)

            # Phase 4: clear stale graph state for this file before re-projecting.
            # In full-rebuild mode this is a no-op (graphs were just cleared by
            # build()); in incremental mode it cleans up old edges from
            # modified files so we don't accumulate ghost references.
            self._clear_file_state(relative)

            raw_links = [link.strip() for link in WIKI_LINK_PATTERN.findall(doc.content)]
            file_etype = doc.metadata.get("entity_type", "") or _etype_from_path(relative)
            file_label = doc.metadata.get("title", file_path.stem)

            # Phase 5: keep the entity registry incrementally in sync with
            # frontmatter edits. Without this call, modified-file entity_type
            # / title / aliases changes would only land in the registry on
            # the next full rebuild. Idempotent — _registry.add merges
            # aliases and respects authority hierarchy. Registry persistence
            # happens in save() below via self._registry.save().
            self._register_file_as_entity(relative, file_path.stem, doc.metadata)

            # Phase 4: cache the per-file snapshot so future incremental boots
            # can re-project against the current registry without re-reading
            # the file. RAW link text (not resolved slugs) so renames + new
            # registry entries are picked up automatically on next load.
            self._wikilink_index[relative] = {
                "label": file_label,
                "entity_type": file_etype,
                "wiki_links": raw_links,
            }
            self._wikilink_index_dirty = True

            edges, _slugs = self._add_file_to_graphs(
                relative, file_label, file_etype, raw_links,
            )
            edges_created += edges

        return edges_created, scanned_paths

    def rebuild_registry_from_files(self) -> int:
        """Populate the entity registry from scanned file frontmatter.

        Walks the same directories as build(), reads each markdown file's
        frontmatter, and registers every file that represents an entity
        (has entity_type in frontmatter OR lives under a path-typed dir like
        system/agents/ or system/skills/).

        Each file contributes: canonical_name (title), entity_type, aliases.
        Authority = "system" (agent-observed from file), never downgrades if
        the entity already exists with higher authority.

        Returns the number of entities added or updated.
        """
        if not self._vault:
            return 0

        # Phase 1 of the incremental-build refactor: the file-walk loop body
        # was extracted into _scan_for_registry() so future phases can pass a
        # delta (added/modified files) instead of the full file list.
        files = self._vault.list_files(pattern="**/*.md")
        count = self._scan_for_registry(files)

        if count:
            self._registry.save()

        return count

    def _register_file_as_entity(
        self,
        relative: str,
        file_stem: str,
        metadata: dict,
    ) -> str:
        """Register one file as a registry entity if its frontmatter implies one.

        Phase 5 — pure helper extracted from ``_scan_for_registry`` so the
        same per-file logic can be called from ``_scan_files_full`` after a
        modified file is re-read. This keeps the registry incrementally in
        sync with frontmatter edits (new entity_type, new aliases) without
        waiting for a full ``rebuild_registry_from_files()`` call.

        Returns the slug if the file produced a registry entry, otherwise
        ``""``. Caller batches ``self._registry.save()`` after.

        Files whose ``entity_type`` is missing or matches a structural type
        that should NOT be a first-class entity (``source_summary``,
        ``synthesis``, ``decision_record``) are skipped — they participate
        in the graph as file_nodes but not as registry entries.
        """
        etype = metadata.get("entity_type", "") or _etype_from_path(relative)
        if not etype or etype in ("source_summary", "synthesis", "decision_record"):
            return ""

        # Entity name: prefer frontmatter title, then name field, then filename stem
        raw_name = (
            metadata.get("title")
            or metadata.get("name")
            or file_stem
        )
        if not raw_name:
            return ""

        # 2026-06-03 graph audit: clean pipeline prefixes ("Digest: ") and a
        # trailing extension (".md") so a real document node gets a human name
        # instead of "Digest: X.md", then reject anything still structurally
        # junk (sentence fragments, placeholders). Without this, the file-scan
        # path bypassed the junk gate that add_triple already enforces.
        name = _clean_entity_display_name(raw_name)
        if is_junk_entity_name(name):
            log.debug("file-scan: skipped junk entity name %r (from %s)", name, relative)
            return ""

        # Aliases: frontmatter aliases + filename stem + the original raw name
        # (so a search for the old "Digest: X.md" form still resolves).
        aliases: list[str] = []
        fm_aliases = metadata.get("aliases")
        if isinstance(fm_aliases, list):
            aliases.extend(str(a) for a in fm_aliases if a)
        elif isinstance(fm_aliases, str) and fm_aliases.strip():
            aliases.append(fm_aliases.strip())
        if file_stem and file_stem != name:
            aliases.append(file_stem)
        if raw_name and raw_name != name:
            aliases.append(raw_name)

        slug = self._registry.add(
            name=name,
            entity_type=etype,
            authority="system",
            aliases=aliases or None,
            decay_condition="never",  # file-backed entities don't decay
        )
        return slug or ""

    def _scan_for_registry(self, files: list[Path]) -> int:
        """Walk markdown files, register every entity-bearing one.

        Pure file-scan body extracted from rebuild_registry_from_files() (Phase
        1 of the incremental-build refactor — see
        tasks/plan-incremental-graph-build.md). Phase 5 further extracted the
        per-file registration into ``_register_file_as_entity`` so the same
        helper can be called from ``_scan_files_full`` for incremental
        registry updates. Caller is responsible for calling
        ``self._registry.save()`` after this if the returned count > 0.

        Returns the number of entities added or updated.
        """
        _SCAN_PREFIXES = (
            "knowledge/", "memory/", "system/identity/", "journal/",
            "system/agents/", "system/skills/", "projects/", "goals/",
        )
        _SKIP_PATTERNS = _GRAPH_SCAN_SKIP_PATTERNS  # arch:deterministic — function-local alias to the module-level constant
        _SKIP_BASENAMES = _GRAPH_SCAN_SKIP_BASENAMES  # arch:deterministic — function-local alias to the module-level constant

        count = 0

        for file_path in files:
            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            if not any(relative.startswith(p) for p in _SCAN_PREFIXES):
                continue
            if any(s in relative for s in _SKIP_PATTERNS):
                continue
            # Skip any dot-prefixed path segment (.pytest_cache/, .git/, .venv/, etc.)
            if any(part.startswith(".") for part in relative.split("/") if part):
                continue
            basename = relative.rsplit("/", 1)[-1]
            if basename in _SKIP_BASENAMES:
                continue
            # Skip SKILL.md file-structure: every skill dir has a SKILL.md,
            # that IS the skill — don't skip it.

            try:
                doc = self._vault.read(relative)
            except Exception:
                continue

            slug = self._register_file_as_entity(relative, file_path.stem, doc.metadata)
            if slug:
                count += 1

        return count

    def refresh_structural_triples(self) -> int:
        """Re-run the structural overlay and project new edges onto the graph.

        Call this after a project/task/goal file is created or updated so
        the new relationship shows up in the graph without a full rebuild.
        Deduped by (subject, predicate, object), so re-running is safe.
        Returns the number of triples added or refreshed.
        """
        added = self._overlay_structural_triples()
        if added:
            self._overlay_spo_edges()
            self.save()
        return added

    def _collect_structural_candidate_files(self) -> list[Path]:
        """Markdown files the structural overlay actually reads.

        ``_overlay_structural_triples`` filters every walked file by
        ``_etype_from_path`` down to ``{project, goal, task, ai_agent}`` and
        discards the rest, so globbing the whole ``**/*.md`` tree (≈1700 files
        on a large vault) just to keep a few dozen structural files is pure
        waste — and ``refresh_structural_triples`` paid that full cost on every
        compile cycle. Globbing only ``_STRUCTURAL_OVERLAY_ROOTS`` yields an
        IDENTICAL set of structural records (the discarded wiki files never
        produced any), so this is behaviour-preserving — just bounded to
        O(structural files). ``list_files`` returns ``[]`` for a non-existent
        root, so a fresh vault without ``system/agents/`` is handled silently.
        """
        if not self._vault:
            return []
        seen: set[Path] = set()
        out: list[Path] = []
        for root in _STRUCTURAL_OVERLAY_ROOTS:
            for fp in self._vault.list_files(root, "**/*.md"):
                if fp not in seen:
                    seen.add(fp)
                    out.append(fp)
        return out

    def _overlay_structural_triples(self, files: list[Path] | None = None) -> int:
        """Extract SPO triples from project/task/goal frontmatter.

        Projects reference their related goals + assigned agents, and tasks
        reference their parent project — all as frontmatter fields that code
        manipulates but the graph never saw. This method walks those files
        once, resolves slug references to canonical titles, and emits:

        - (project_title, ``has_goal``, goal_title)   -- from related_goals
        - (agent_title, ``works_on``, project_title)  -- from assigned_agents
        - (task_title, ``part_of``, project_title)    -- from project field

        Triples are deduped against existing ones by (subject, predicate,
        object), so rerunning build() doesn't create duplicates. Authority is
        ``system`` (file-derived, not user-confirmed).

        2026-05-12 perf: callers that already walked the vault can pass the
        ``files`` list to skip a second ``list_files`` glob. On Wolf's
        1700-article vault the recursive glob takes 40+ seconds on Windows
        (antivirus scan + ACL checks per file). ``build()`` globs once and
        threads the result through — saves ~40s per build. When ``files``
        is None the function falls back to its own glob (back-compat for
        ``refresh_structural_triples`` and any external caller).

        Returns the number of triples added or refreshed.
        """
        if not self._vault:
            return 0

        # Phase 1 of the incremental-build refactor: the file-walk that
        # populates the structural lookup dicts was extracted into
        # _collect_structural_records() so future phases can pass a delta
        # (added/modified files) instead of the full file list.
        if files is None:
            # Layer-4 (2026-06-07): only project/goal/task/agent files produce
            # structural records — walk just those roots instead of the whole
            # ~1700-file vault. Behaviour-preserving (the discarded wiki files
            # never produced any structural record); bounds the per-compile
            # refresh_structural_triples call to O(structural files).
            files = self._collect_structural_candidate_files()
        (
            project_titles,
            goal_titles,
            agent_titles,
            project_records,
            task_records,
        ) = self._collect_structural_records(files)

        def _coerce_list(value) -> list[str]:
            if value is None:
                return []
            if isinstance(value, list):
                return [str(v).strip() for v in value if v is not None and str(v).strip()]
            if isinstance(value, str):
                stripped = value.strip()
                if not stripped:
                    return []
                return [stripped]
            return [str(value)]

        added = 0
        touched_ids: set[int] = set()

        for project_title, meta, rel in project_records:
            # project has_goal goal — only if the goal actually exists
            for goal_ref in _coerce_list(meta.get("related_goals")):
                if goal_ref not in goal_titles:
                    log.debug("Structural: skipping has_goal — %s not found in goals", goal_ref)
                    continue
                resolved = goal_titles[goal_ref]
                tid = self.add_triple(
                    project_title, "has_goal", resolved,
                    authority="system", source_file=rel,
                    subject_type="project", object_type="goal",
                    knowledge_type="intentional",
                    confidence=0.95,
                    decay_condition="never",
                    epistemic_status="verified",
                )
                touched_ids.add(tid)
                added += 1

            # agent works_on project — only if the agent actually exists
            for agent_ref in _coerce_list(meta.get("assigned_agents")):
                if agent_ref not in agent_titles:
                    log.debug("Structural: skipping works_on — %s not found in agents", agent_ref)
                    continue
                resolved = agent_titles[agent_ref]
                tid = self.add_triple(
                    resolved, "works_on", project_title,
                    authority="system", source_file=rel,
                    subject_type="ai_agent", object_type="project",
                    knowledge_type="declarative",
                    confidence=0.95,
                    decay_condition="never",
                    epistemic_status="verified",
                )
                touched_ids.add(tid)
                added += 1

            # project uses kb  (linked_kbs → knowledge boundaries as concepts)
            for kb_ref in _coerce_list(meta.get("linked_kbs")):
                kb_label = str(kb_ref).strip()
                if not kb_label:
                    continue
                # KBs aren't formal entities — treat them as concept nodes
                # labeled by their slug. Humans see "KB: general" style titles
                # in the wiki; here we use the raw slug so the edge resolves.
                tid = self.add_triple(
                    project_title, "uses", kb_label,
                    authority="system", source_file=rel,
                    subject_type="project", object_type="concept",
                    knowledge_type="declarative",
                    confidence=0.95,
                    decay_condition="never",
                    epistemic_status="verified",
                )
                touched_ids.add(tid)
                added += 1

        for task_title, meta, rel in task_records:
            project_ref = meta.get("project")
            if project_ref and str(project_ref) in project_titles:
                resolved_project = project_titles[str(project_ref)]
                tid = self.add_triple(
                    task_title, "part_of", resolved_project,
                    authority="system", source_file=rel,
                    subject_type="task", object_type="project",
                    knowledge_type="declarative",
                    confidence=0.95,
                    decay_condition="never",
                    epistemic_status="verified",
                )
                touched_ids.add(tid)
                added += 1

            # task assigned_to agent — only if the agent actually exists
            agent_ref = meta.get("assigned_agent")
            if agent_ref:
                agent_ref_str = str(agent_ref).strip()
                if agent_ref_str and agent_ref_str in agent_titles:
                    resolved_agent = agent_titles[agent_ref_str]
                    tid = self.add_triple(
                        task_title, "assigned_to", resolved_agent,
                        authority="system", source_file=rel,
                        subject_type="task", object_type="ai_agent",
                        knowledge_type="declarative",
                        confidence=0.95,
                        decay_condition="never",
                        epistemic_status="verified",
                    )
                    touched_ids.add(tid)
                    added += 1

        # Retract structural triples whose source file was deleted or whose
        # frontmatter link was removed. A triple is "structural" if its source
        # file sits under projects/ or goals/ AND its predicate is one of the
        # structural relations. If this pass didn't touch it, the underlying
        # relationship no longer exists — mark retracted and cascade along
        # justification chains (so inferred inverses like `has_part` also go).
        structural_prefixes = ("projects/", "goals/")
        structural_predicates = {"has_goal", "works_on", "part_of", "uses", "assigned_to"}
        now = _now_iso()
        to_retract_ids: list[int] = []
        for triple in self._triples:
            if triple.get("status") != "active":
                continue
            if triple.get("predicate") not in structural_predicates:
                continue
            sources = triple.get("source_files") or []
            if not any(s.startswith(p) for s in sources for p in structural_prefixes):
                continue
            if triple.get("id") in touched_ids:
                continue
            triple["status"] = "retracted"
            triple["epistemic_status"] = "retracted"
            triple["last_verified"] = now
            triple["t_expired"] = now  # Phase 7 bi-temporal
            self._refresh_indexed_fields(triple)  # P2.6: status + epistemic_status changed
            self._dirty = True
            to_retract_ids.append(triple["id"])

        # Cascade: inferred triples that depended on a retracted one lose
        # their premise entirely — not just downgrade to uncertain, since
        # the source file is definitively gone. Walk justification chains
        # iteratively until no new retractions happen (handles inverse
        # inferences and chains from inverses).
        if to_retract_ids:
            retracted_set = set(to_retract_ids)
            changed = True
            while changed:
                changed = False
                for triple in self._triples:
                    if triple.get("status") != "active":
                        continue
                    justifiers = triple.get("justified_by") or []
                    if not justifiers:
                        continue
                    if any(j in retracted_set for j in justifiers):
                        triple["status"] = "retracted"
                        triple["epistemic_status"] = "retracted"
                        triple["last_verified"] = now
                        triple["t_expired"] = now  # Phase 7 bi-temporal
                        self._refresh_indexed_fields(triple)  # P2.6: status + epistemic_status changed
                        retracted_set.add(triple["id"])
                        self._dirty = True
                        changed = True

        return added

    def _resolve_structural_index_path(self) -> Path | None:
        """Resolve the on-disk path of the structural-records cache.

        Returns ``None`` when no vault is wired (test stubs etc.).
        """
        if not self._vault:
            return None
        try:
            if self._vault.paths is not None:
                return self._vault.paths.resolve(_STRUCTURAL_INDEX_PATH)
            return self._vault.vault_dir / _STRUCTURAL_INDEX_PATH
        except Exception:  # pragma: no cover — defensive
            return None

    def _load_structural_index(self) -> dict[str, dict]:
        """Load the on-disk structural cache. Fail-soft at every error.

        Returns a ``{relative_path: {mtime, etype, ...fields}}`` dict.
        Empty dict on first boot, missing file, corrupt JSON, schema
        mismatch, or any read failure. Callers then walk the filesystem
        and call ``_vault.read`` only for entries whose mtime differs
        from the cached value (or for new entries).
        """
        path = self._resolve_structural_index_path()
        if path is None or not path.is_file():
            return {}
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            return {}
        if not raw.strip():
            return {}
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            log.warning("StructuralIndex: %s is corrupt (%s) — discarding", path, exc)
            return {}
        if not isinstance(payload, dict):
            return {}
        if payload.get("schema_version") != _STRUCTURAL_INDEX_SCHEMA_VERSION:
            log.info(
                "StructuralIndex: schema_version mismatch (stored=%s, expected=%s) — discarding",
                payload.get("schema_version"), _STRUCTURAL_INDEX_SCHEMA_VERSION,
            )
            return {}
        files = payload.get("files")
        if not isinstance(files, dict):
            return {}
        return files

    def _save_structural_index(self, cache: dict[str, dict]) -> None:
        """Persist the structural cache atomically (tmp + rename).

        Fail-soft on any IO error. The cache is purely an optimization;
        a failed write just means the next boot does the full re-read.
        """
        path = self._resolve_structural_index_path()
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = {
                "schema_version": _STRUCTURAL_INDEX_SCHEMA_VERSION,
                "files": cache,
            }
            tmp = path.with_suffix(path.suffix + ".tmp")
            tmp.write_text(json.dumps(payload), encoding="utf-8")
            tmp.replace(path)
        except OSError:
            log.debug("StructuralIndex: write to %s failed", path, exc_info=True)

    def _collect_structural_records(
        self,
        files: list[Path],
    ) -> tuple[dict[str, str], dict[str, str], dict[str, str], list[tuple[str, dict, str]], list[tuple[str, dict, str]]]:
        """Walk markdown files, extract project/goal/task/agent metadata.

        Pure file-scan body extracted from _overlay_structural_triples()
        (Phase 1 of the incremental-build refactor — see
        tasks/plan-incremental-graph-build.md). No behavior change vs. the
        inlined version: same path-based etype inference, same per-type slug
        / title resolution, same skip-on-read-failure semantics.

        Returns ``(project_titles, goal_titles, agent_titles, project_records,
        task_records)``:

        - ``project_titles[slug] -> title``
        - ``goal_titles[slug] -> title``
        - ``agent_titles[agent_key] -> title``
        - ``project_records: [(title, metadata, relative_path), ...]``
        - ``task_records: [(title, metadata, relative_path), ...]``

        2026-05-12 perf: per-file mtime cache at
        ``memory/graph/structural_index.json``. On the second + later
        boots, files whose mtime matches the cache skip the
        ``_vault.read`` (the actual cost — ~30s on a 1700-file vault).
        Only new + modified structural files are re-read.

        Plus periodic GIL yield in the file walk so the asyncio loop
        keeps ticking when the FIRST boot (or a post-mass-edit boot)
        actually has to read many files. Mirrors the established
        pattern in ``_scan_files_full`` and ``_project_wikilink_index``.
        """
        project_titles: dict[str, str] = {}
        goal_titles: dict[str, str] = {}
        agent_titles: dict[str, str] = {}
        project_records: list[tuple[str, dict, str]] = []
        task_records: list[tuple[str, dict, str]] = []

        cache = self._load_structural_index()
        next_cache: dict[str, dict] = {}
        processed = 0

        for file_path in files:
            processed += 1
            # Foreground-first GIL yield — keeps the asyncio loop responsive
            # during the structural-overlay file walk even when many files
            # need fresh reads.
            self._gil_yield(processed)

            if self._vault.paths:
                relative = self._vault.paths.to_logical(file_path)
            else:
                relative = str(file_path.relative_to(self._vault.vault_dir)).replace("\\", "/")

            etype = _etype_from_path(relative)
            if etype not in {"project", "goal", "task", "ai_agent"}:
                continue

            # Cache lookup: same mtime as before → reuse the parsed
            # metadata. Misses fall through to _vault.read.
            try:
                current_mtime = file_path.stat().st_mtime
            except OSError:
                continue
            cached = cache.get(relative)
            metadata: dict | None = None
            if (
                isinstance(cached, dict)
                and cached.get("etype") == etype
                and isinstance(cached.get("mtime"), (int, float))
                and abs(float(cached["mtime"]) - current_mtime) < 1e-6
                and isinstance(cached.get("metadata"), dict)
            ):
                metadata = dict(cached["metadata"])  # defensive copy
            else:
                try:
                    doc = self._vault.read(relative)
                except Exception:
                    continue
                metadata = doc.metadata

            # Persist what we resolved for next boot.
            next_cache[relative] = {
                "mtime": current_mtime,
                "etype": etype,
                "metadata": metadata,
            }

            if etype == "project":
                parts = relative.split("/")
                if len(parts) < 3 or parts[0] != "projects":
                    continue
                slug = parts[1]
                title = metadata.get("title") or slug
                project_titles[slug] = title
                project_records.append((title, metadata, relative))

            elif etype == "goal":
                parts = relative.split("/")
                if len(parts) != 2 or parts[0] != "goals":
                    continue
                slug = parts[1].removesuffix(".md")
                title = metadata.get("title") or slug
                goal_titles[slug] = title

            elif etype == "task":
                title = metadata.get("title") or file_path.stem
                task_records.append((title, metadata, relative))

            elif etype == "ai_agent":
                agent_key = file_path.stem
                agent_title = metadata.get("title") or metadata.get("name") or agent_key
                agent_titles[agent_key] = agent_title

        # Save the fresh cache. Deleted structural files naturally drop
        # out because they're absent from ``next_cache``. Save is
        # best-effort — a failure here just means the next boot does the
        # full read again.
        self._save_structural_index(next_cache)

        return project_titles, goal_titles, agent_titles, project_records, task_records

    def merge_duplicate_nodes(self, *, persist: bool = True) -> int:
        """Public wrapper for the deterministic file/entity node-collapse pass.

        Runs the same algorithm ``build()`` runs at the end of a full graph
        rebuild (group by slugified label, file node wins, redirect edges).
        Exposed so the agent-driven graph-curator can sweep stale duplicates
        between full rebuilds — e.g. when KB ingest adds new edges to an
        entity-name node that should have been collapsed onto a file node.

        When ``persist=True`` (default), saves the graph after merging so
        the result survives restart. ``build()`` already saves at the end
        of a full rebuild so callers from inside build() should pass
        ``persist=False`` to avoid the redundant write — but the existing
        callsite uses the private ``_merge_duplicate_nodes`` directly so
        the public method always saves by default.

        Returns the number of duplicate nodes collapsed (zero is fine —
        the sweep simply found nothing to do).
        """
        merged = self._merge_duplicate_nodes()
        if merged and persist:
            try:
                self.save()
            except Exception:
                log.exception("merge_duplicate_nodes: save raised")
        return merged

    def _merge_duplicate_nodes(self) -> int:
        """Collapse duplicate graph nodes that represent the same entity.

        Two duplication patterns:
        1. File node + display-name entity node for the same markdown page
           (e.g. "system/agents/researcher.md" + "Researcher").
        2. Case/spacing variants of the same label
           (e.g. "Researcher" + "researcher" + "researcher-1").

        Strategy:
        - Group nodes by slugified label.
        - Winner priority: type=file > type=entity with entity_type > type=entity.
        - Redirect all edges from losers to the winner, then drop losers.

        Returns the number of nodes merged (losers removed).
        """
        merged = 0

        # Group by slug(label). File nodes are keyed by their filename stem so
        # they cluster with wikilink nodes that reference them.
        groups: dict[str, list[str]] = {}
        for node in list(self._graph.nodes):
            data = self._graph.nodes[node]
            ntype = data.get("type", "")
            label = data.get("label", node)
            if ntype == "file":
                # Use the display label (from frontmatter title) for grouping
                key = _slugify(label)
            else:
                key = _slugify(str(node))
            if not key:
                continue
            groups.setdefault(key, []).append(node)

        def _rank(node_id: str) -> tuple[int, int, int]:
            """Sort key: higher is better. (type_rank, has_etype, degree)"""
            data = self._graph.nodes[node_id]
            ntype = data.get("type", "")
            type_rank = 2 if ntype == "file" else 1
            has_etype = 1 if data.get("entity_type") else 0
            return (type_rank, has_etype, self._graph.degree(node_id))

        processed = 0
        for key, node_ids in groups.items():
            processed += 1
            # Foreground-first GIL yield — same defense-in-depth pattern as
            # _scan_files_full, _project_wikilink_index,
            # _collect_structural_records. The merge loop iterates ~920
            # groups on Wolf's vault doing per-group edge redirection with
            # nested neighbor walks; same GIL-starvation class on bigger vaults.
            self._gil_yield(processed)
            if len(node_ids) < 2:
                continue

            # Pick winner (highest rank)
            node_ids.sort(key=_rank, reverse=True)
            winner = node_ids[0]
            losers = node_ids[1:]

            winner_data = self._graph.nodes[winner]

            # Fill in winner's entity_type from losers if empty
            if not winner_data.get("entity_type"):
                for loser in losers:
                    loser_etype = self._graph.nodes[loser].get("entity_type")
                    if loser_etype:
                        winner_data["entity_type"] = loser_etype
                        break

            for loser in losers:
                # Redirect edges: for every (loser, neighbor), add (winner, neighbor)
                for neighbor in list(self._graph.neighbors(loser)):
                    if neighbor == winner:
                        continue
                    edge_data = self._graph.get_edge_data(loser, neighbor) or {}
                    if self._graph.has_edge(winner, neighbor):
                        existing = self._graph.edges[winner, neighbor]
                        # Merge relations list if present
                        if "relations" in edge_data or "relations" in existing:
                            combined = set(existing.get("relations", []))
                            combined.update(edge_data.get("relations", []))
                            if edge_data.get("relation"):
                                combined.add(edge_data["relation"])
                            if existing.get("relation"):
                                combined.add(existing["relation"])
                            existing["relations"] = sorted(combined)
                        existing["weight"] = existing.get("weight", 1.0) + edge_data.get("weight", 1.0)
                    else:
                        self._graph.add_edge(winner, neighbor, **edge_data)

                # Move node_sources entries
                if loser in self._node_sources:
                    self._node_sources.setdefault(winner, set()).update(self._node_sources[loser])
                    del self._node_sources[loser]

                self._graph.remove_node(loser)

                # Same for wikilink graph
                if self._wikilink_graph.has_node(loser):
                    for neighbor in list(self._wikilink_graph.neighbors(loser)):
                        if neighbor == winner:
                            continue
                        edge_data = self._wikilink_graph.get_edge_data(loser, neighbor) or {}
                        if not self._wikilink_graph.has_node(winner):
                            self._wikilink_graph.add_node(
                                winner, **self._graph.nodes[winner],
                            )
                        if not self._wikilink_graph.has_edge(winner, neighbor):
                            self._wikilink_graph.add_edge(winner, neighbor, **edge_data)
                    self._wikilink_graph.remove_node(loser)

                merged += 1

        return merged

    def _overlay_spo_edges(self) -> int:
        """Add edges from SPO triples onto both SPO graph and combined graph."""
        edges_created = 0
        _seen = 0
        for t in self._triples:
            # Foreground-first GIL yield — this loops over every triple
            # (~8,400 on Wolf's vault) doing registry lookups + networkx edge
            # ops with no I/O; previously zero yields, a direct contributor to
            # the loop-block class.
            _seen += 1
            self._gil_yield(_seen)
            if t["status"] != "active" or not t.get("object"):
                continue

            # Owner-as-frame: keep the rendered graph free of owner-frame
            # edges. Symmetric with the add_triple write gate — the owner
            # is a node only for their genuine ego-network, never a hub.
            # No-op until prime_owner_frame/ensure_user_identity sets the slug.
            if self._owner_slug and (
                t["subject"] == self._owner_slug or t.get("object") == self._owner_slug
            ) and not self._owner_edge_kept(t.get("predicate"), t.get("object")):
                continue

            subj_name = self._registry.get_name(t["subject"])
            obj_name = self._registry.get_name(t.get("object"))
            if not subj_name or subj_name == "?" or not obj_name or obj_name == "?":
                continue

            weight = AUTHORITY_WEIGHTS.get(t.get("authority", "inferred"), 1.0) * t.get("confidence", 0.8)

            # SPO graph (directed)
            if not self._spo_graph.has_node(subj_name):
                self._spo_graph.add_node(subj_name, type="entity", label=subj_name)
            if not self._spo_graph.has_node(obj_name):
                self._spo_graph.add_node(obj_name, type="entity", label=obj_name)

            if self._spo_graph.has_edge(subj_name, obj_name):
                existing = self._spo_graph[subj_name][obj_name]
                existing["weight"] = existing.get("weight", 1.0) + weight
                relations = existing.get("relations", [])
                if t["predicate"] not in relations:
                    relations.append(t["predicate"])
                    existing["relations"] = relations
            else:
                self._spo_graph.add_edge(
                    subj_name, obj_name,
                    relation=t["predicate"], relations=[t["predicate"]],
                    weight=weight, source="spo",
                )
                edges_created += 1

            # Combined graph (undirected, for backwards compat)
            if not self._graph.has_node(subj_name):
                self._graph.add_node(subj_name, type="entity", label=subj_name)
            if not self._graph.has_node(obj_name):
                self._graph.add_node(obj_name, type="entity", label=obj_name)

            if self._graph.has_edge(subj_name, obj_name):
                existing = self._graph[subj_name][obj_name]
                existing["weight"] = existing.get("weight", 1.0) + weight
                relations = existing.get("relations", [])
                if t["predicate"] not in relations:
                    relations.append(t["predicate"])
                    existing["relations"] = relations
            else:
                self._graph.add_edge(
                    subj_name, obj_name,
                    relation=t["predicate"], relations=[t["predicate"]],
                    weight=weight, source="spo",
                )

        return edges_created

    def _cross_reference_triples(self) -> int:
        """Match triples to wiki articles that mention the same entities.

        For each active triple, if both subject and object entities appear
        in a wiki article's [[wikilinks]], that article "expresses" the triple.

        Builds bidirectional index:
        - triple gets wiki_refs (article paths)
        - _article_triples maps article path -> triple IDs

        2026-06-06 perf: this used to be O(triples × articles) — a nested loop
        of ~8,400 × ~1,700 ≈ 14M iterations with no GIL yield, the dominant
        cause of multi-second event-loop blocks during a graph build. Rewritten
        to O(triples + articles) via an inverted ``slug -> [article_paths]``
        index built once. The index lists are kept in ``_article_entities``
        insertion order so ``wiki_refs`` ordering and the ``_article_triples``
        append order are byte-identical to the old scan (locked by test).
        """
        xref_count = 0

        # Clear existing wiki_refs on triples (kept identical to prior behavior;
        # _article_triples is intentionally NOT cleared here — the full-rebuild
        # path clears it upstream).
        for t in self._triples:
            t.pop("wiki_refs", None)

        # Inverted index: entity slug -> article paths mentioning it, in
        # _article_entities insertion order (each article appears at most once
        # per slug because article_slugs is a set). O(articles).
        slug_to_articles: dict[str, list[str]] = {}
        for article_path, article_slugs in self._article_entities.items():
            for slug in article_slugs:
                slug_to_articles.setdefault(slug, []).append(article_path)

        _seen = 0
        for t in self._triples:
            # Foreground-first GIL yield — clicks always win over this pass.
            _seen += 1
            self._gil_yield(_seen)

            # Cross-reference active AND superseded/contested triples
            # (superseded triples indicate stale article content)
            if t["status"] not in ("active", "superseded", "contested"):
                continue

            subj_slug = t["subject"]
            obj_slug = t.get("object")  # None for literals

            subj_articles = slug_to_articles.get(subj_slug)
            if not subj_articles:
                continue  # subject mentioned in no article → no refs

            if obj_slug is None:
                # Literal triple: subject presence is enough. Fresh list so
                # wiki_refs never aliases the shared index list.
                refs = list(subj_articles)
            else:
                obj_set = set(slug_to_articles.get(obj_slug, ()))
                if not obj_set:
                    continue
                # Iterate the (small) subject list in _article_entities order,
                # keep those also mentioning the object → preserves ordering.
                refs = [a for a in subj_articles if a in obj_set]

            if not refs:
                continue

            for article_path in refs:
                bucket = self._article_triples.setdefault(article_path, [])
                if t["id"] not in bucket:
                    bucket.append(t["id"])

            t["wiki_refs"] = refs
            xref_count += 1

        return xref_count

    def get_article_triples(self, article_path: str) -> list[dict]:
        """Get all triples that are expressed in a wiki article.

        TTL-cached (P1.5 Phase C) + invalidated on every mutation.
        """
        return self._read_arg_keyed_cache(
            cache_attr="_article_triples_cache",
            lock=self._article_triples_cache_lock,
            key=(article_path,),
            compute=lambda: self._compute_article_triples(article_path),
        )

    def _compute_article_triples(self, article_path: str) -> list[dict]:
        """Compute article-triples list. Pure read — no caching, no mutation."""
        triple_ids = self._article_triples.get(article_path, [])
        results = []
        for t in self._triples:
            if t["id"] in triple_ids and t["status"] == "active":
                results.append({
                    "id": t["id"],
                    "subject": self._registry.get_name(t["subject"]),
                    "predicate": t["predicate"],
                    "object": self._registry.get_name(t.get("object")) or t.get("object_literal"),
                    "confidence": t["confidence"],
                    "authority": t["authority"],
                    "epistemic_status": t.get("epistemic_status", "believed"),
                })
        return results

    def get_triple_articles(self, triple_id: int) -> list[str]:
        """Get all wiki articles that express a given triple.

        TTL-cached (P1.5 Phase C) + invalidated on every mutation.
        """
        return self._read_arg_keyed_cache(
            cache_attr="_triple_articles_cache",
            lock=self._triple_articles_cache_lock,
            key=(triple_id,),
            compute=lambda: self._compute_triple_articles(triple_id),
        )

    def _compute_triple_articles(self, triple_id: int) -> list[str]:
        """Compute triple-articles list. Pure read — no caching, no mutation."""
        for t in self._triples:
            if t["id"] == triple_id:
                return t.get("wiki_refs", [])
        return []

    # ── Temporal queries ──

    def query_entity_at(
        self, entity: str, date: str, time_type: str = "world", *, exclude_gated: bool = False,
    ) -> dict | None:
        """Query what was known about an entity at a specific point in time.

        time_type is a bi-temporal selector (Graphiti-inspired, 2026-04-24):

        - ``"world"`` (default, backwards compatible): returns triples that
          were TRUE in reality at the given date. Uses `valid_from` /
          `valid_until` — the world-time axis.
          Filter: ``valid_from <= date AND (valid_until is None OR valid_until > date)``.

        - ``"system"``: returns what we BELIEVED at the given date. Uses
          `t_created` / `t_expired` — the system-time axis. Answers
          "what was in my knowledge base on date X" even if the fact
          was already stale in reality or we later learned it was wrong.
          Filter: ``t_created <= date AND (t_expired is None OR t_expired > date)``.

        Both axes are orthogonal. A fact can be world-true but
        system-expired (we retracted our belief) or world-expired but
        system-current (we still believe a stale fact — usually a bug
        the dream phases eventually catch).
        """
        slug = self._registry.resolve(entity)
        if not slug:
            return None

        ent = self._registry.entities[slug]
        facts: dict[str, list[dict]] = {}
        use_system = time_type == "system"

        for t in self._triples:
            if t["subject"] != slug and t.get("object") != slug:
                continue
            if exclude_gated and self._fact_gated(t):
                continue

            if use_system:
                # System-time axis: when was this row "alive in our knowledge"?
                # Missing t_created is treated permissively (pre-migration row,
                # assume it was always there) so legacy rows never vanish.
                t_created = t.get("t_created")
                t_expired = t.get("t_expired")
                if t_created and t_created > date:
                    continue  # not yet known at this date
                if t_expired and t_expired <= date:
                    continue  # already invalidated in our KB at this date
                axis_from = t_created
                axis_until = t_expired
                axis_from_key = "t_created"
                axis_until_key = "t_expired"
            else:
                # World-time axis (legacy default).
                valid_from = t.get("valid_from", t.get("source_date", ""))
                valid_until = t.get("valid_until")
                if valid_from and valid_from > date:
                    continue
                if valid_until and valid_until <= date:
                    continue
                axis_from = valid_from
                axis_until = valid_until
                axis_from_key = "valid_from"
                axis_until_key = "valid_until"

            pred = t["predicate"]
            if t["subject"] == slug:
                obj_display = self._registry.get_name(t.get("object")) or t.get("object_literal", "?")
                facts.setdefault(pred, []).append({
                    "value": obj_display,
                    "confidence": t["confidence"],
                    "authority": t["authority"],
                    "epistemic_status": t.get("epistemic_status", "believed"),
                    axis_from_key: axis_from,
                    axis_until_key: axis_until,
                })

        if not facts:
            return None

        return {
            "entity": {
                "name": ent["canonical_name"],
                "type": ent.get("entity_type", "thing"),
            },
            "as_of": date,
            "time_type": "system" if use_system else "world",
            "facts": facts,
        }

    def entity_timeline(
        self,
        entity: str,
        *,
        since: str | None = None,
        until: str | None = None,
        limit: int = 50,
        exclude_gated: bool = False,
    ) -> dict | None:
        """Date-ordered belief-change timeline for an entity — "what changed
        about X" (tightening C8, the round-1 Gap-5 exposure).

        Walks ALL triples touching the entity — including superseded /
        retracted / decayed tombstones that ``query_entity`` deliberately
        hides — and emits one event per dated lifecycle transition:

        - ``learned``          — the belief entered the KB (``t_created`` /
                                 ``first_seen`` / ``source_date``)
        - ``superseded``       — replaced by a newer contradicting belief
                                 (carries ``replaced_by`` when the successor
                                 is still resolvable)
        - ``retracted``        — belief withdrawn (user rejection, sweep, …)
        - ``no_longer_true``   — world-time validity closed (``valid_until``)
                                 while the row itself wasn't tombstoned
        - any other non-active status (``decayed``, ``rejected_hypothesis``…)
                                 → an event named after the status

        ``since``/``until`` filter on the event date (ISO, inclusive /
        exclusive). Returns newest-first, capped at ``limit`` with a TRUE
        pre-cap ``total`` + ``has_more`` (Rule 20). ``None`` when the entity
        doesn't resolve.
        """
        slug = self._registry.resolve(entity)
        if not slug:
            return None
        ent = self._registry.entities[slug]

        def _day(value: object) -> str | None:
            s = str(value or "")[:10]
            return s if len(s) == 10 else None

        by_id: dict[int, dict] = {
            t["id"]: t for t in self._triples if t.get("id") is not None
        }
        events: list[dict] = []
        for t in self._triples:
            if t.get("subject") != slug and t.get("object") != slug:
                continue
            if exclude_gated and self._fact_gated(t):
                continue
            fact = self._triple_text(t)
            base = {
                "fact": fact,
                "authority": t.get("authority"),
                "status": t.get("status"),
            }
            learned = _day(t.get("t_created")) or _day(t.get("first_seen")) or _day(t.get("source_date"))
            if learned:
                events.append({"date": learned, "event": "learned", **base})
            status = t.get("status")
            if status == "superseded":
                ev: dict = {
                    "date": _day(t.get("superseded_at")) or _day(t.get("t_expired"))
                    or _day(t.get("valid_until")) or learned,
                    "event": "superseded",
                    **base,
                }
                successor = by_id.get(t.get("superseded_by"))
                if successor is not None and not (exclude_gated and self._fact_gated(successor)):
                    ev["replaced_by"] = self._triple_text(successor)
                if ev["date"]:
                    events.append(ev)
            elif status == "retracted":
                d = _day(t.get("t_expired")) or _day(t.get("last_verified"))
                if d:
                    events.append({"date": d, "event": "retracted", **base})
            elif status not in (None, "active", "contested"):
                d = _day(t.get("t_expired"))
                if d:
                    events.append({"date": d, "event": str(status), **base})
            elif t.get("valid_until"):
                d = _day(t.get("valid_until"))
                if d:
                    events.append({"date": d, "event": "no_longer_true", **base})

        if since:
            events = [e for e in events if e["date"] >= str(since)[:10]]
        if until:
            events = [e for e in events if e["date"] < str(until)[:10]]
        events.sort(key=lambda e: (e["date"], e["event"], e["fact"]), reverse=True)

        total = len(events)
        limit = max(1, int(limit or 50))
        return {
            "entity": {
                "name": ent["canonical_name"],
                "type": ent.get("entity_type", "thing"),
            },
            "events": events[:limit],
            "total": total,          # true pre-cap count (Rule 20)
            "has_more": total > limit,
            "since": since,
            "until": until,
        }

    # ── Confidence propagation ──

    def propagate_change(self, triple_id: int) -> dict:
        """When a triple changes status, cascade along justification chains.

        Epistemic cascade follows two paths (in order of priority):
        1. Justification dependencies: triples whose justified_by includes the
           changed triple are directly invalidated (their premise is gone).
        2. Source-file heuristic (secondary): triples from the same source get
           downgraded to "uncertain" as a weaker guilt-by-association signal.
           This is a fallback for triples without explicit justification links.

        Verified facts are immune to cascade — they have independent justification
        from user confirmation.
        """
        triple = None
        for t in self._triples:
            if t["id"] == triple_id:
                triple = t
                break
        if not triple:
            return {"affected_articles": [], "affected_triples": [], "triple_id": triple_id}

        changed_status = triple.get("epistemic_status", "believed")
        is_negative = changed_status in ("superseded", "contested", "retracted")

        affected_triples = []
        cascade_truncated = False
        _max_cascade_depth = _load_memory_policy()["max_cascade_depth"]

        if is_negative:
            visited = {triple_id}

            # Phase 1: Follow justification chains (proper belief revision).
            # If triple A justified triple B, and A is retracted, B loses its ground.
            # Depth-limited BFS prevents cycles and unbounded cascades.
            # Fix #9: Don't break on depth limit — skip the deep node but continue
            # processing other nodes in the queue. Also mark triples beyond the
            # limit so they can be identified as having incomplete justification.
            queue: list[tuple[int, int]] = [(triple_id, 0)]  # (id, depth)
            while queue:
                current_id, depth = queue.pop(0)
                if depth >= _max_cascade_depth:
                    # Don't break — other items in queue at shallower depth may still need processing.
                    # Mark this as truncated so the caller knows the cascade was incomplete.
                    cascade_truncated = True
                    log.warning(
                        "Cascade depth limit (%d) reached at triple #%d — "
                        "marking as cascade_truncated",
                        _max_cascade_depth, current_id,
                    )
                    continue  # skip this node but keep processing the queue
                for t in self._triples:
                    if t["id"] in visited or t["status"] != "active":
                        continue
                    if t.get("epistemic_status") in ("verified", "superseded", "retracted"):
                        continue  # Verified facts have independent justification
                    if current_id in t.get("justified_by", []):
                        # This triple's justification is invalidated
                        new_status = "uncertain"
                        # If we're AT the depth limit, mark as cascade_incomplete
                        # so health checks can detect triples with unresolved dependencies
                        if depth + 1 >= _max_cascade_depth:
                            t["cascade_incomplete"] = True
                        t["epistemic_status"] = new_status
                        self._refresh_indexed_fields(t)  # P2.6: epistemic_status changed
                        visited.add(t["id"])
                        queue.append((t["id"], depth + 1))
                        affected_triples.append({
                            "id": t["id"],
                            "subject": self._registry.get_name(t["subject"]),
                            "predicate": t["predicate"],
                            "object": self._registry.get_name(t.get("object")) or t.get("object_literal"),
                            "new_status": new_status,
                            "reason": f"justified by invalidated triple #{current_id}",
                        })

            # Phase 2: Source-file heuristic (weaker signal, secondary).
            # Only affects triples NOT already caught by justification chains
            # and NOT already verified.
            # Tightened: must share BOTH source file AND subject entity.
            # A job change for Wolf shouldn't make "Alice knows Bob" uncertain
            # just because both facts came from the same meeting notes.
            if triple.get("source_files"):
                invalidated_subject = triple["subject"]
                for t in self._triples:
                    if t["id"] in visited or t["status"] != "active":
                        continue
                    if t.get("epistemic_status") in ("verified", "superseded", "retracted"):
                        continue
                    # Must share the same subject entity (not just source file)
                    if t["subject"] != invalidated_subject:
                        continue
                    shared_sources = set(t.get("source_files", [])) & set(triple.get("source_files", []))
                    if shared_sources:
                        t["epistemic_status"] = "uncertain"
                        self._refresh_indexed_fields(t)  # P2.6: epistemic_status changed
                        visited.add(t["id"])
                        affected_triples.append({
                            "id": t["id"],
                            "subject": self._registry.get_name(t["subject"]),
                            "predicate": t["predicate"],
                            "object": self._registry.get_name(t.get("object")) or t.get("object_literal"),
                            "new_status": "uncertain",
                            "reason": f"shares source with invalidated triple #{triple_id}",
                        })

        if affected_triples:
            self._dirty = True

        # Find affected wiki articles
        affected_articles = list(triple.get("wiki_refs", []))
        subj_slug = triple["subject"]
        for article_path, article_slugs in self._article_entities.items():
            if subj_slug in article_slugs and article_path not in affected_articles:
                affected_articles.append(article_path)

        return {
            "triple_id": triple_id,
            "status": triple.get("status"),
            "epistemic_status": changed_status,
            "subject": self._registry.get_name(triple["subject"]),
            "predicate": triple["predicate"],
            "affected_articles": affected_articles,
            "affected_triples": affected_triples,
            "cascaded": len(affected_triples),
            "cascade_truncated": cascade_truncated,  # Fix #9: True if depth limit was hit
        }

    def get_stale_articles(self) -> list[dict]:
        """Find wiki articles that may contain outdated information.

        An article is potentially stale if any of its backing triples have been
        superseded, contested, or retracted.

        TTL-cached (P1.5) + invalidated on every mutation.
        """
        return self._read_with_cache(
            cache_attr="_stale_articles_cache",
            at_attr="_stale_articles_cache_at",
            lock=self._stale_articles_cache_lock,
            compute=self._compute_stale_articles,
        )

    def _compute_stale_articles(self) -> list[dict]:
        """Compute stale articles list. Pure read — no caching, no mutation."""
        stale = []
        seen = set()

        for article_path, triple_ids in self._article_triples.items():
            if article_path in seen:
                continue

            stale_triples = []
            for t in self._triples:
                if t["id"] not in triple_ids:
                    continue
                es = t.get("epistemic_status", "believed")
                status = t.get("status", "active")
                if es in ("superseded", "contested", "retracted") or status in ("superseded", "decayed"):
                    stale_triples.append({
                        "id": t["id"],
                        "subject": self._registry.get_name(t["subject"]),
                        "predicate": t["predicate"],
                        "object": self._registry.get_name(t.get("object")) or t.get("object_literal"),
                        "status": t.get("epistemic_status"),
                    })

            if stale_triples:
                seen.add(article_path)
                stale.append({
                    "article": article_path,
                    "stale_triples": stale_triples,
                    "total_triples": len(triple_ids),
                })

        stale.sort(key=lambda x: len(x["stale_triples"]), reverse=True)
        return stale

    # ── Query methods (backwards compat) ──

    def get_connected(self, entity: str, depth: int = 2) -> list[dict]:
        """Get all entities connected within N hops (combined graph)."""
        if entity not in self._graph:
            for node in self._graph.nodes:
                if node.lower() == entity.lower():
                    entity = node
                    break
            else:
                return []

        connected = []
        visited = {entity}
        queue = [(entity, 0)]

        while queue:
            current, d = queue.pop(0)
            if d > 0:
                node_data = self._graph.nodes[current]
                edge_data = self._graph.edges.get((entity, current), {})
                connected.append({
                    "entity": current,
                    "type": node_data.get("type", "unknown"),
                    "label": node_data.get("label", current),
                    "distance": d,
                    "sources": sorted(self._node_sources.get(current, set())),
                    "relations": edge_data.get("relations", [edge_data.get("relation", "connected")]),
                    "weight": edge_data.get("weight", 1.0),
                })

            if d < depth:
                for neighbor in self._graph.neighbors(current):
                    if neighbor not in visited:
                        visited.add(neighbor)
                        queue.append((neighbor, d + 1))

        connected.sort(key=lambda x: (-x.get("weight", 1.0), x["distance"]))
        return connected

    def search_entities(self, query: str) -> list[dict]:
        """Search for entities by name. Combines registry search with graph data.

        TTL-cached (P1.5 Phase C) + invalidated on every mutation. Query
        is normalised to lowercase BEFORE caching so ``"Alice"`` and
        ``"alice"`` share one cache entry.
        """
        return self._read_arg_keyed_cache(
            cache_attr="_search_entities_cache",
            lock=self._search_entities_cache_lock,
            key=(query.lower(),),
            compute=lambda: self._compute_search_entities(query),
        )

    def _compute_search_entities(self, query: str) -> list[dict]:
        """Compute entity-search result list. Pure read — no caching, no mutation."""
        query_lower = query.lower()
        results = []
        seen = set()

        # Search NetworkX nodes
        for node in self._graph.nodes:
            node_data = self._graph.nodes[node]
            if node_data.get("type") == "entity" and query_lower in node.lower():
                results.append({
                    "entity": node,
                    "connections": self._graph.degree(node),
                    "sources": sorted(self._node_sources.get(node, set())),
                })
                seen.add(node.lower())

        # Search registry entities
        for slug, ent in self._registry.entities.items():
            name = ent["canonical_name"]
            if name.lower() in seen:
                continue
            match = query_lower in name.lower()
            if not match:
                match = any(query_lower in a.lower() for a in ent.get("aliases", []))
            if match:
                triple_count = sum(
                    1 for t in self._triples
                    if t["status"] == "active" and (t["subject"] == slug or t.get("object") == slug)
                )
                results.append({
                    "entity": name,
                    "entity_type": ent.get("entity_type", "thing"),
                    "authority": ent.get("authority", "inferred"),
                    "connections": self._graph.degree(name) if name in self._graph else 0,
                    "triples": triple_count,
                    "sources": sorted(self._node_sources.get(name, set())),
                })

        results.sort(key=lambda x: x.get("connections", 0) + x.get("triples", 0), reverse=True)
        return results

    def get_graph_data(self, *, allow_stale: bool = False) -> dict:
        """Get full graph as nodes + edges for UI visualization.

        TTL-cached (P1.5) + invalidated on every mutation. Single-flight via
        ``threading.Lock`` so concurrent /api/graph/data polls collapse to
        one compute.

        ``allow_stale=True`` returns the LAST successfully computed payload
        instantly, even if the cache has since been invalidated by mutations —
        stale-while-revalidate for the graph UI's instant first paint. On a
        live vault every chat turn / ingest dirties the cache, so a "quick"
        capped request otherwise pays the full multi-second recompute. Callers
        using stale data are expected to follow up with a fresh request (the
        graph page fetches the full payload in parallel).
        """
        if allow_stale:
            last = getattr(self, "_graph_data_last", None)
            if last is not None:
                return last
        result = self._read_with_cache(
            cache_attr="_graph_data_cache",
            at_attr="_graph_data_cache_at",
            lock=self._graph_data_cache_lock,
            compute=self._compute_graph_data,
        )
        # Never-invalidated stale copy for allow_stale readers.
        self._graph_data_last = result
        return result

    def _compute_graph_data(self) -> dict:
        """Compute full graph nodes+edges. Pure read — no caching, no mutation."""
        # Build entity_type lookup from registry — index by name, slug, and lowercase
        etype_map: dict[str, str] = {}
        if self._registry:
            for ent in self._registry.list_all():
                name = ent.get("name", "")
                slug = ent.get("slug", "")
                etype = ent.get("entity_type", "thing")
                if etype and etype != "thing":
                    if name:
                        etype_map[name] = etype
                        etype_map[name.lower()] = etype
                    if slug:
                        etype_map[slug] = etype

        # Also index entity_type from wiki article frontmatter (node attributes)
        for node in self._graph.nodes:
            data = self._graph.nodes[node]
            node_etype = data.get("entity_type", "")
            if node_etype and node_etype not in ("", "source_summary", "synthesis", "decision_record"):
                etype_map[node] = node_etype
                etype_map[data.get("label", node)] = node_etype

        # Per-node CLS system-layer map. A node participates in a layer if any
        # non-retracted triple touching it (as subject or object) carries that
        # system_layer. Drives the graph UI's "Memory Layer" filter + the
        # Episodic/Semantic/Rejected presets — WITHOUT this the UI had no layer
        # signal and those controls silently filtered nothing. Keyed by the raw
        # subject/object slug; the node loop also probes by label as a fallback.
        layer_map: dict[str, set[str]] = {}
        for t in self._triples:
            if t.get("status") == "retracted":
                continue
            layer = t.get("system_layer") or "neocortical"
            subj = t.get("subject")
            obj = t.get("object")
            if subj:
                layer_map.setdefault(subj, set()).add(layer)
            if obj and not t.get("object_literal"):
                layer_map.setdefault(obj, set()).add(layer)

        # Nodes whose registry entity is retracted/decayed must NOT surface in
        # the graph view even when they persist in the combined NetworkX graph
        # (wiki-page / wikilink-derived nodes survive a registry status flip).
        # 2026-07-06 epistemic audit: sweep_junk-retracted junk (dates,
        # {templates}, file-paths, …) kept showing because this node loop reads
        # self._graph, not the registry status. Build the exclusion set once
        # (slug + canonical name, lowercased) and skip matches below.
        _hidden_node_keys: set[str] = set()
        if self._registry:
            for ent in self._registry.list_all(include_decayed=True):
                if ent.get("status") in ("retracted", "decayed"):
                    for key in (ent.get("slug", ""), ent.get("canonical_name", "")):
                        k = str(key).strip().lower()
                        if k:
                            _hidden_node_keys.add(k)

        nodes = []
        seen_node_ids: set[str] = set()
        for node in self._graph.nodes:
            data = self._graph.nodes[node]
            label = data.get("label", node)
            if (
                str(node).strip().lower() in _hidden_node_keys
                or str(label).strip().lower() in _hidden_node_keys
            ):
                continue  # registry entity retracted/decayed → hide the node
            # Try: exact label, exact node id, lowercase label, hyphenated label
            entity_type = (
                etype_map.get(label) or etype_map.get(node)
                or etype_map.get(label.lower())
                or etype_map.get(label.lower().replace(" ", "-"))
                or ""
            )
            nd: dict = {
                "id": node,
                "label": label,
                "type": data.get("type", "unknown"),
                "connections": self._graph.degree(node),
            }
            if entity_type:
                nd["entity_type"] = entity_type
            # Attach the CLS layers this node participates in (episodic /
            # semantic / rejected). Probe by node id first, then label forms —
            # subject/object slugs usually equal the node id but wiki-derived
            # nodes may be keyed by label.
            layers = (
                layer_map.get(node)
                or layer_map.get(label)
                or layer_map.get(label.lower())
                or layer_map.get(label.lower().replace(" ", "-"))
            )
            if layers:
                nd["system_layers"] = sorted(layers)
            # Surface the file paths this entity was extracted from. Drives the
            # graph UI's Scope filter (Main / Dedicated bases / My Projects)
            # without forcing the frontend to guess membership via edge-walk.
            # File nodes are themselves their own source. Empty/missing source
            # set is omitted so the wire payload stays small for the (common)
            # case of orphan registry entities.
            sources = self._node_sources.get(node)
            if data.get("type") == "file":
                nd["sources"] = [node]
            elif sources:
                nd["sources"] = sorted(sources)
            nodes.append(nd)
            seen_node_ids.add(node)

        # Surface registry-backed entities that aren't yet in the combined
        # graph — happens when the only triples touching them lack a valid
        # object (e.g. light-dream episodes where the LLM identifies a
        # person but doesn't extract a full relationship). Without this,
        # such entities exist in the SPO layer + entity registry but are
        # invisible in the UI graph view.
        if self._registry:
            for ent in self._registry.list_all():
                # EntityRegistry stores the human-readable label as
                # ``canonical_name`` (not ``name``). list_all() merges
                # slug into each record for us.
                name = ent.get("canonical_name") or ent.get("name") or ""
                slug = ent.get("slug", "")
                if not name:
                    continue
                # The combined graph may already have a node keyed by the
                # canonical name OR by the slug — skip either form to
                # avoid duplicating nodes that are already present.
                if name in seen_node_ids or (slug and slug in seen_node_ids):
                    continue
                etype = ent.get("entity_type", "thing")
                nd = {
                    "id": name,
                    "label": name,
                    "type": "entity",
                    "connections": 0,
                }
                if etype:
                    nd["entity_type"] = etype
                nodes.append(nd)
                seen_node_ids.add(name)
                if slug:
                    etype_map.setdefault(slug, etype)

        edges = []
        for u, v in self._graph.edges:
            edge_data = self._graph.edges[u, v]
            edges.append({
                "source": u,
                "target": v,
                "relation": edge_data.get("relation", "related"),
                "relations": edge_data.get("relations", []),
                "weight": edge_data.get("weight", 1.0),
                "semantic": edge_data.get("source") == "spo",
            })

        # Fallback: if the combined graph is empty (build() hasn't run yet,
        # or the server crashed mid-build last boot), surface the persisted
        # SPO triples directly so the user sees edges immediately instead of
        # an empty graph. Reads are O(triples) but the serialization is the
        # same shape so the UI is none the wiser. Runs only when in-memory
        # edges are zero — once build() completes, this branch never fires.
        if not edges and self._triples:
            seen_nodes_set = {n["id"] for n in nodes}
            for t in self._triples:
                if t.get("status") in ("retracted", "superseded"):
                    continue
                subject = t.get("subject", "")
                obj = t.get("object", "")
                predicate = t.get("predicate", "related_to")
                if not subject or not obj:
                    continue
                # Ensure endpoints exist as nodes — the registry loop above
                # surfaces registered entities but triples may reference
                # entities that weren't registered (e.g. concept-class
                # values that were deduped). Without synthesising these
                # the UI drops the edge silently.
                for endpoint in (subject, obj):
                    if endpoint not in seen_nodes_set:
                        nodes.append({
                            "id": endpoint,
                            "label": endpoint,
                            "type": "entity",
                            "connections": 0,
                            "entity_type": etype_map.get(endpoint, "thing"),
                        })
                        seen_nodes_set.add(endpoint)
                edges.append({
                    "source": subject,
                    "target": obj,
                    "relation": predicate,
                    "relations": [predicate],
                    "weight": 1.0,
                    "semantic": True,
                })

        return {
            "nodes": nodes,
            "edges": edges,
            "node_count": len(nodes),
            "edge_count": len(edges),
            # Rule 20 uniform shape: the full (uncapped) response IS the total,
            # so total_* mirror node_count/edge_count and capped is False. The
            # ?cap=N path (_cap_graph_by_degree) overrides these with the true
            # pre-cap totals + capped=True, so both responses share one shape.
            "total_node_count": len(nodes),
            "total_edge_count": len(edges),
            "capped": False,
            "has_more": False,
        }

    def _read_arg_keyed_cache(
        self,
        *,
        cache_attr: str,
        lock: threading.Lock,
        key: tuple,
        compute: Callable[[], Any],
    ) -> Any:
        """Arg-keyed TTL + single-flight cache wrapper.

        Per-method dict mapping hashable args-tuple → (value, timestamp).
        Same TTL knob (``_query_cache_ttl``) as the slot caches. Lock is
        held only during compute-on-miss; reads outside the lock are
        race-tolerant (concurrent invalidation re-binds the dict, the
        read falls through to a recompute under the lock).
        """
        ttl = self._query_cache_ttl
        cache: dict[tuple, tuple[Any, float]] = getattr(self, cache_attr)
        if ttl > 0:
            entry = cache.get(key)
            if entry is not None:
                value, at = entry
                if time.time() - at < ttl:
                    return value

        with lock:
            # Re-read the cache reference inside the lock: a concurrent
            # invalidate_query_caches() may have replaced the dict.
            cache = getattr(self, cache_attr)
            if ttl > 0:
                entry = cache.get(key)
                if entry is not None:
                    value, at = entry
                    if time.time() - at < ttl:
                        return value

            result = compute()
            if ttl > 0:
                cache[key] = (result, time.time())
            return result

    def _read_with_cache(
        self,
        *,
        cache_attr: str,
        at_attr: str,
        lock: threading.Lock,
        compute: Callable[[], Any],
    ) -> Any:
        """Generic TTL + single-flight cache wrapper around a pure compute.

        Pattern: read cache outside lock (fast path); on miss/expiry,
        acquire lock + re-check + compute. ``self._query_cache_ttl == 0``
        disables — every call recomputes (tests that observe compute count).

        Per-cache locks (passed in) so a slow compute on one cache doesn't
        block concurrent readers of a different cache.
        """
        cached = getattr(self, cache_attr)
        ttl = self._query_cache_ttl
        if cached is not None and ttl > 0:
            age = time.time() - getattr(self, at_attr)
            if age < ttl:
                return cached

        with lock:
            cached = getattr(self, cache_attr)
            if cached is not None and ttl > 0:
                age = time.time() - getattr(self, at_attr)
                if age < ttl:
                    return cached

            result = compute()
            if ttl > 0:
                setattr(self, cache_attr, result)
                setattr(self, at_attr, time.time())
            return result

    def node_edge_counts(self) -> tuple[int, int]:
        """Read the map totals without waiting for degree rankings and triple statistics."""
        graph = self._graph
        return graph.number_of_nodes(), graph.number_of_edges()

    def get_stats(self) -> dict:
        """Graph statistics including SPO triple data.

        TTL-cached + invalidated on every mutation. Single-flight via
        ``threading.Lock`` so concurrent dashboard polls collapse to one
        compute pass. Set ``self._stats_cache_ttl = 0`` to disable caching
        (tests that need to observe every compute call).
        """
        return self._read_with_cache(
            cache_attr="_stats_cache",
            at_attr="_stats_cache_at",
            lock=self._stats_cache_lock,
            compute=self._compute_stats,
        )

    def predicate_counts(self) -> dict[str, int]:
        """TRUE count of ACTIVE triples per predicate (Rule 20).

        The ontology overview's usage column — what tells the user whether a
        predicate can be deleted and whether an adopted stub actually earns
        its place. Same plain scan as the authority/epistemic breakdowns in
        ``_compute_stats``; sync, so route callers offload via ``to_thread``.
        """
        counts: dict[str, int] = {}
        for t in self._triples:
            if t.get("status") != "active":
                continue
            predicate = t.get("predicate") or ""
            if predicate:
                counts[predicate] = counts.get(predicate, 0) + 1
        return counts

    def predicate_type_patterns(self) -> dict[tuple[str, str, str], int]:
        """TRUE count of ACTIVE triples per shape of fact (Rule 20):
        ``(subject_type, predicate, object_type)``, where ``object_type`` is
        ``"literal"`` for a plain value.

        The observed side of the ontology: what the stored facts actually
        look like, to set beside what the ontology declares. Types come from
        the entity registry (a triple stores slugs, not types), so a subject
        or object the registry no longer holds counts as ``thing`` — the same
        answer ``resolve_entity_type`` gives an unknown type. Sync full scan,
        like ``predicate_counts``; route callers offload via ``to_thread``.
        """
        type_of: dict[str, str] = {}

        def _type(slug: str) -> str:
            hit = type_of.get(slug)
            if hit is None:
                hit = self._registry.get_type(slug).value
                type_of[slug] = hit
            return hit

        patterns: dict[tuple[str, str, str], int] = {}
        for t in self._triples:
            if t.get("status") != "active":
                continue
            predicate = t.get("predicate") or ""
            subject = t.get("subject") or ""
            if not predicate or not subject:
                continue
            obj = t.get("object")
            key = (_type(subject), predicate, _type(obj) if obj else "literal")
            patterns[key] = patterns.get(key, 0) + 1
        return patterns

    def fallback_wording_counts(self) -> dict[str, int]:
        """TRUE count of ACTIVE catch-all facts per predicate they were
        written with (Rule 20). What a gap signal is worth in stored facts:
        these are the facts that get their relation back when the predicate
        is defined. Facts stored before 2026-11-10 carry no wording."""
        counts: dict[str, int] = {}
        for t in self._triples:
            if t.get("status") != "active" or t.get("predicate") != "related_to":
                continue
            if t.get("epistemic_status") in _REJECTION_STATUSES:
                continue  # never re-typed, so not worth anything to a signal
            wording = t.get("original_predicate")
            if wording:
                counts[wording] = counts.get(wording, 0) + 1
        return counts

    def ontology_coverage(self, structural=()) -> dict:
        """TRUE counts behind the ontology's health numbers (Rule 20).

        Every ACTIVE fact is one of three things: stored as the catch-all
        (``related_to``), a filing fact (its predicate is in ``structural``:
        where something was mentioned or filed), or a relationship between
        two things. The same population as :meth:`predicate_counts`, so the
        three add up to its total.

        ``entities_in_relation`` is how many active entities are the subject
        or the object of at least one relationship fact.
        """
        structural = {str(p) for p in structural}
        facts = catch_all = filing = 0
        linked: set[str] = set()
        for t in self._triples:
            if t.get("status") != "active":
                continue
            predicate = t.get("predicate") or ""
            if not predicate:
                continue
            facts += 1
            if predicate == "related_to":
                catch_all += 1
            elif predicate in structural:
                filing += 1
            else:
                linked.add(t["subject"])
                if t.get("object"):
                    linked.add(t["object"])
        in_relation = 0
        for slug in linked:
            entity = self._registry.get(slug)
            if entity is not None and entity.get("status", "active") == "active":
                in_relation += 1
        return {
            "facts": facts,
            "catch_all": catch_all,
            "filing": filing,
            "relationship": facts - catch_all - filing,
            "entities_in_relation": in_relation,
        }

    def retype_fallback_triples(self, *, persist: bool = True) -> dict:
        """Give catch-all facts back the predicate they were written with,
        wherever the ontology now defines it (by name or as another name).

        Runs when a predicate is adopted and once at the owner's start. It
        is a function of the fact and the ontology alone, so running it
        twice, or in two processes, gives the same answer.

        A fact is left as it is, and counted, when the predicate does not
        allow its subject or object type (``skipped_wrong_type``), when the
        same fact already exists under the predicate (``skipped_duplicate``),
        or when that exact fact was deliberately rejected
        (``skipped_rejected``). Inference rules are not run for a re-typed
        fact.

        The rejected case is the re-learn guard ``add_triple`` enforces (E7):
        a belief the user retracted, or REM moved to the counterfactual
        layer, must not come back because the same relationship arrived in
        other words and those words were later made a name of it. Here the
        answer is always "leave it": this pass cannot tell whether the
        catch-all fact or the rejection came last, and the fact is not lost,
        it stays ``related_to`` with its wording. The check reads the facts
        themselves, not ``_dedup_index`` (active rows only, so a retracted
        row is absent from it after a load) and not the subject index.
        """
        from agntspace.memory.ontology import PREDICATE_ALIASES, PREDICATES

        report = {
            "retyped": 0, "skipped_wrong_type": 0, "skipped_duplicate": 0,
            "skipped_rejected": 0, "by_predicate": {},
        }
        rejected = {
            (r["subject"], r["predicate"], r.get("object") or r.get("object_literal"))
            for r in self._triples
            if isinstance(r, dict) and r.get("epistemic_status") in _REJECTION_STATUSES
        }
        for idx, t in enumerate(self._triples):
            if not isinstance(t, dict) or t.get("status") != "active" or t.get("predicate") != "related_to":
                continue
            if t.get("epistemic_status") in _REJECTION_STATUSES:
                continue  # a rejection is not given a more specific meaning
            wording = t.get("original_predicate")
            if not wording:
                continue
            canonical = PREDICATE_ALIASES.get(wording, wording)
            if canonical == "related_to" or canonical not in PREDICATES:
                continue
            obj_slug = t.get("object")
            verdict = validate_triple(
                canonical,
                self._registry.get_type(t["subject"]),
                self._registry.get_type(obj_slug) if obj_slug else None,
                is_literal=not obj_slug,
                strict=True,
            )
            if not verdict.valid:
                report["skipped_wrong_type"] += 1
                continue
            obj_key = obj_slug or t.get("object_literal")
            new_key = (t["subject"], canonical, obj_key)
            if new_key in rejected:
                report["skipped_rejected"] += 1
                continue
            if self._dedup_index.get(new_key) not in (None, idx):
                report["skipped_duplicate"] += 1
                continue
            old_key = (t["subject"], "related_to", obj_key)
            if self._dedup_index.get(old_key) == idx:
                del self._dedup_index[old_key]
            t["predicate"] = canonical
            self._dedup_index[new_key] = idx
            if obj_slug:
                subj_name = self._registry.get_name(t["subject"])
                obj_name = self._registry.get_name(obj_slug)
                for g in (self._spo_graph, self._graph):
                    if g.has_edge(subj_name, obj_name):
                        relations = g[subj_name][obj_name].setdefault("relations", [])
                        if canonical not in relations:
                            relations.append(canonical)
            self._refresh_indexed_fields(t)
            report["retyped"] += 1
            report["by_predicate"][canonical] = report["by_predicate"].get(canonical, 0) + 1
        if report["retyped"]:
            self._dirty = True
            if persist:
                self.save()
        return report

    def _compute_stats(self) -> dict:
        """Compute graph statistics. Pure read — no caching, no mutation."""
        entities = [n for n, d in self._graph.nodes(data=True) if d.get("type") == "entity"]
        files = [n for n, d in self._graph.nodes(data=True) if d.get("type") == "file"]

        most_connected = sorted(
            [(n, self._graph.degree(n)) for n in entities],
            key=lambda x: x[1], reverse=True,
        )[:10]

        active_triples = [t for t in self._triples if t["status"] == "active"]
        decayed_triples = [t for t in self._triples if t.get("status") == "decayed"]
        superseded_triples = [t for t in self._triples if t.get("status") == "superseded"]

        authority_counts: dict[str, int] = {}
        for t in active_triples:
            auth = t.get("authority", "inferred")
            authority_counts[auth] = authority_counts.get(auth, 0) + 1

        epistemic_counts: dict[str, int] = {}
        for t in active_triples:
            es = t.get("epistemic_status", "believed")
            epistemic_counts[es] = epistemic_counts.get(es, 0) + 1

        knowledge_type_counts: dict[str, int] = {}
        for t in active_triples:
            kt = t.get("knowledge_type", "declarative")
            knowledge_type_counts[kt] = knowledge_type_counts.get(kt, 0) + 1

        registry_stats = self._registry.stats()

        return {
            "total_nodes": self._graph.number_of_nodes(),
            "total_edges": self._graph.number_of_edges(),
            "wiki_entities": len(entities),
            "files": len(files),
            "wikilink_edges": self._wikilink_graph.number_of_edges(),
            "spo_edges": self._spo_graph.number_of_edges(),
            "most_connected": [{"entity": n, "connections": c} for n, c in most_connected],
            "spo": {
                "entities": registry_stats["total"],
                "entity_types": registry_stats["by_type"],
                "active_triples": len(active_triples),
                "decayed_triples": len(decayed_triples),
                "superseded_triples": len(superseded_triples),
                "authority_breakdown": authority_counts,
                "epistemic_breakdown": epistemic_counts,
                "knowledge_types": knowledge_type_counts,
            },
            "extraction_quality": self.get_extraction_metrics(),
            # Write-gate rejection tally (2026-07-06 epistemic audit) — how much
            # junk the two chokepoints blocked, by reason. Non-zero here means
            # the gate is actively working; a Phase-4 review surface will read
            # this to show the user what was kept out.
            "write_gate_rejections": dict(self._rejection_stats),
            # Phase 6 — last-build observability. Empty until first build()
            # completes; otherwise carries mode + timing + delta counters.
            "last_build": dict(self._last_build_summary),
        }
