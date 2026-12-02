"""Unified Entity Registry — single source of truth for all entities.

Every subsystem (memory graph, KB wiki, agent tools, vault search) references
entities through this registry. One slug, one canonical name, one set of aliases.

Storage: memory/graph/entities.json (vault-centric, same as before but now
the registry owns it exclusively).
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import threading
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.memory.ontology import EntityType, resolve_entity_type
from agntspace.text import sanitize_name as _sanitize_name
from agntspace.text import strip_comma_descriptor as _strip_comma_descriptor
from agntspace.text.slug import ascii_slug

if TYPE_CHECKING:
    from agntspace.vault.reader import VaultReader
    from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)

_ENTITIES_PATH = "memory/graph/entities.json"
_ENTITY_INDEXES_PATH = "memory/graph/entity_indexes.json"
_ENTITY_INDEXES_SCHEMA_VERSION = 2  # bump when on-disk shape changes
# v2 (2026-07-18, F3): alias-index collision demotion. A generic alias claimed
# by 2+ distinct entities (measured: 'skill' → 188 slugs) is now NON-RESOLVING
# instead of silently resolving to whichever entity was indexed last. The bump
# invalidates v1 snapshots, which persisted the wrong last-write-wins winner.

# Sentinel distinguishing "key absent" from "key present holding None" on
# dict.pop — an embedding vector is never None, but the distinction is what
# lets invalidate_embedding_cache bump the version ONLY on a real eviction.
_MISSING = object()

# ── Resolution thresholds ──
_EMBEDDING_RESOLVE = 0.82       # Tier 3 cutoff (embedding cosine)
_SEQUENCE_RESOLVE = 0.92        # Tier 4 cutoff (SequenceMatcher, hardened 2026-04-17)


@lru_cache(maxsize=65_536)
def _character_counts(value: str) -> tuple[tuple[str, int], ...]:
    """Return an immutable character histogram for fuzzy upper bounds.

    Canonical names and aliases are compared repeatedly across queries.  A
    bounded process cache avoids rebuilding the same histogram while keeping
    the resolver free of per-entity mutable index state.
    """
    return tuple(Counter(value).items())


def _on_async_event_loop() -> bool:
    """True when the current thread is running an asyncio event loop.

    Calling a synchronous ``httpx.Client`` request (or any blocking I/O) from
    here would freeze every pending FastAPI request for the duration of the
    HTTP round-trip — 8 s on cold-start Ollama and 50 ms even on warm calls.
    With thousands of entities that's minutes of stacked blockage on the main
    loop. Callers on the loop MUST skip embedding and fall back to the string
    tiers; background work (graph build runs in a pool executor) still runs
    embedding normally because ``get_running_loop()`` raises there.
    """
    try:
        asyncio.get_running_loop()
        return True
    except RuntimeError:
        return False


def _slugify(name: str) -> str:
    """Convert entity name to a stable, ASCII-safe slug ID.

    Thin wrapper over the shared :func:`agntspace.text.slug.ascii_slug` (Rule
    12 — one slug generator for the whole codebase). The registry's contract:

    * **Accents fold, never delete** — "Älvsala Bastuförening" →
      "alvsala-bastuforening", not the old "lvsala-bastuf-rening" (the bare
      ``[^a-z0-9]`` rule turned ö into a separator and split the word, and
      collided "Örebro" with an unrelated "Rebro").
    * **Non-Latin names get a ``ent-<sha1>`` hash** rather than collapsing to
      the empty slug — two distinct CJK/Cyrillic names must not both key the
      registry at "" (F4). ``hash_fallback=True`` selects that behaviour.
    * **Migration-safe.** Existing rows keyed on the old delete-style slug
      still resolve: ``EntityRegistry.resolve`` falls through the changed
      exact-slug tier to the canonical-name tier (which holds the real
      accented name) and returns the STORED slug — so no entity orphans and
      no duplicate is minted. Test-locked in
      ``tests/unit/memory/test_entity_registry.py::TestAccentTransliteration``.

    The wrapper is kept (rather than importing ``ascii_slug`` directly at every
    call site) because ``_slugify`` is imported by name across the memory layer
    (graph.py, this module's own resolvers) and the hash-fallback contract is
    registry-specific.
    """
    return ascii_slug(name, hash_fallback=True)


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _differs_only_in_digits(a: str, b: str) -> bool:
    """Return True if *a* and *b* differ only in their digit characters.

    "oldentity0" vs "oldentity1" → True (same letters, different digits).
    "sarah chen" vs "sarah c."   → False (letters differ).
    """
    alpha_a = re.sub(r"\d", "", a)
    alpha_b = re.sub(r"\d", "", b)
    return alpha_a == alpha_b and a != b


class RegistrySnapshotReader:
    """Read-only consumer of the EntityRegistry on-disk index snapshot.

    Sprint γ.3 Phase 2 (2026-05-15). Worker processes that only need
    name → slug resolution can construct one of these from the snapshot
    file written by :meth:`EntityRegistry.save` without taking the
    write-side lock, holding a VaultWriter, or loading entities.json
    (which can be megabytes on heavy vaults).

    **Contract — tier-1 + tier-1b + tier-2 only.** Mirrors the first
    three resolution tiers of :meth:`EntityRegistry.resolve`:

    1. Exact slug match — derived from the union of ``name_index``
       values (every entity contributes one canonical-name entry).
    2. Exact canonical-name match (case-insensitive) via ``name_index``.
    3. Alias match via ``alias_index``.

    Tier-3 (embedding cosine) and tier-4 (SequenceMatcher) are NOT
    supported — callers that need fuzzy resolution must use the full
    :class:`EntityRegistry`. The snapshot's contract is "what the
    persisted indexes know"; embedding state lives in a separate cache
    that's not part of the snapshot, and fuzzy matching would need the
    full entity catalog which we deliberately don't carry here.

    Construction paths:

    - :meth:`from_vault` — load + validate from disk. Returns None on
      missing / corrupt / version-mismatched snapshots. Use this from
      worker processes that boot independently of the main registry.
    - :meth:`from_dict` — construct from a pre-parsed snapshot dict.
      Use this from in-process callers (tests, the main process
      passing a snapshot to a child via pickle).

    Instances are **immutable after construction** and **pickleable**.
    All internal collections are `frozenset` / read-only-dict at the
    public boundary so worker processes can share a single instance
    across threads without locking.
    """

    __slots__ = (
        "_name_index",
        "_alias_index",
        "_known_slugs",
        "_entity_count",
        "_schema_version",
        "_saved_at",
    )

    def __init__(
        self,
        *,
        name_index: dict[str, str],
        alias_index: dict[str, str],
        entity_count: int,
        schema_version: int,
        saved_at: str,
    ) -> None:
        # Defensive copies so the caller can't mutate our state by
        # mutating their original dicts post-construction.
        self._name_index: dict[str, str] = dict(name_index)
        self._alias_index: dict[str, str] = dict(alias_index)
        # Tier-1 "is this slug known?" needs a fast set. Build it once
        # from the values of both indexes — every entity contributes
        # exactly one canonical-name entry to name_index, so its slug
        # is always present there. Alias entries point at the same
        # slugs, so the union is exhaustive.
        self._known_slugs: frozenset[str] = frozenset(self._name_index.values())
        self._entity_count: int = int(entity_count)
        self._schema_version: int = int(schema_version)
        self._saved_at: str = str(saved_at)

    # ── Construction ──

    @classmethod
    def from_vault(
        cls, vault_dir: Path | str,
    ) -> RegistrySnapshotReader | None:
        """Load + validate a snapshot from a vault directory.

        Returns None on every failure path (missing file / corrupt JSON
        / non-dict root / schema_version mismatch / malformed indexes).
        Callers MUST handle the None case by falling back to a full
        :class:`EntityRegistry` load.

        The ``entity_count`` field is NOT cross-checked against
        ``entities.json`` here because worker processes typically don't
        load entities.json. If the snapshot is stale relative to
        entities.json, the main process's next :meth:`EntityRegistry.save`
        will rewrite it. Workers consume "what the snapshot says" — the
        main process owns the freshness contract.
        """
        vault_dir = Path(vault_dir)
        snap_path = vault_dir / _ENTITY_INDEXES_PATH
        if not snap_path.exists():
            return None

        try:
            raw = snap_path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except Exception:
            log.debug(
                "RegistrySnapshotReader: snapshot at %s unreadable", snap_path,
                exc_info=True,
            )
            return None

        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data: object) -> RegistrySnapshotReader | None:
        """Construct from a pre-parsed snapshot dict. Same validation
        rules as :meth:`EntityRegistry._load_indexes_locked` minus the
        entity_count cross-check (workers don't have entities.json).
        """
        if not isinstance(data, dict):
            return None
        if data.get("schema_version") != _ENTITY_INDEXES_SCHEMA_VERSION:
            return None

        name_index = data.get("name_index")
        alias_index = data.get("alias_index")
        if not isinstance(name_index, dict) or not isinstance(alias_index, dict):
            return None

        # Coerce + validate every entry. One bad row returns None.
        new_name: dict[str, str] = {}
        for key, value in name_index.items():
            if not isinstance(key, str) or not isinstance(value, str):
                return None
            new_name[key] = value
        new_alias: dict[str, str] = {}
        for key, value in alias_index.items():
            if not isinstance(key, str) or not isinstance(value, str):
                return None
            new_alias[key] = value

        entity_count_raw = data.get("entity_count", 0)
        try:
            entity_count = int(entity_count_raw)
        except (TypeError, ValueError):
            return None

        saved_at = data.get("saved_at", "")
        if not isinstance(saved_at, str):
            saved_at = ""

        return cls(
            name_index=new_name,
            alias_index=new_alias,
            entity_count=entity_count,
            schema_version=_ENTITY_INDEXES_SCHEMA_VERSION,
            saved_at=saved_at,
        )

    # ── Resolution ──

    def resolve(self, name: str) -> str | None:
        """Resolve an entity name to its slug. Tier-1 + tier-1b + tier-2 only.

        - Tier 1: exact slug match (case-preserving slugify of the input)
        - Tier 1b: exact canonical-name match (case-insensitive)
        - Tier 2: exact alias match (case-insensitive)

        Returns None when no tier matches. Callers that need fuzzy /
        embedding-based matching must fall back to the full
        :class:`EntityRegistry`. The snapshot reader's contract is
        intentionally narrow so worker processes can resolve without
        loading the embedding model or holding any locks.
        """
        name = _sanitize_name(name)
        if not name:
            return None
        name_lower = name.lower().strip()
        slug = _slugify(name)

        # Tier 1: exact slug match (was the caller already slugified?)
        if slug in self._known_slugs:
            return slug

        # Tier 1b: exact canonical name
        if name_lower in self._name_index:
            return self._name_index[name_lower]

        # Tier 2: alias match
        if name_lower in self._alias_index:
            return self._alias_index[name_lower]

        return None

    # ── Read-only introspection ──

    @property
    def entity_count(self) -> int:
        """Number of entities captured in the snapshot at save time."""
        return self._entity_count

    @property
    def schema_version(self) -> int:
        """Snapshot schema version (always matches the engine's expected version)."""
        return self._schema_version

    @property
    def saved_at(self) -> str:
        """ISO-8601 UTC timestamp from the snapshot. May be empty on legacy files."""
        return self._saved_at

    @property
    def known_slugs(self) -> frozenset[str]:
        """Frozen view of every slug the snapshot can resolve to."""
        return self._known_slugs

    def __contains__(self, slug: str) -> bool:
        """Membership test: ``'sarah-chen' in reader`` returns True iff
        the snapshot has a name_index entry for that slug.
        """
        return slug in self._known_slugs

    def __len__(self) -> int:
        """Number of known slugs. May differ from :attr:`entity_count`
        only if the snapshot is malformed (the on-disk format guarantees
        they agree)."""
        return len(self._known_slugs)

    def __repr__(self) -> str:
        return (
            f"RegistrySnapshotReader(entities={self._entity_count}, "
            f"names={len(self._name_index)}, aliases={len(self._alias_index)}, "
            f"schema_version={self._schema_version}, saved_at={self._saved_at!r})"
        )

    # ── Pickle support ──
    # __slots__ + simple types make us pickleable by default, but we
    # define __getstate__/__setstate__ explicitly to lock the contract
    # against future __slots__ changes accidentally breaking workers
    # that receive snapshots over IPC.

    def __getstate__(self) -> dict:
        return {
            "name_index": dict(self._name_index),
            "alias_index": dict(self._alias_index),
            "entity_count": self._entity_count,
            "schema_version": self._schema_version,
            "saved_at": self._saved_at,
        }

    def __setstate__(self, state: dict) -> None:
        self._name_index = dict(state["name_index"])
        self._alias_index = dict(state["alias_index"])
        self._known_slugs = frozenset(self._name_index.values())
        self._entity_count = int(state["entity_count"])
        self._schema_version = int(state["schema_version"])
        self._saved_at = str(state["saved_at"])


class EntityRegistry:
    """Canonical registry for all entities in the system.

    Every entity has:
    - slug: stable ID derived from name
    - canonical_name: display name
    - entity_type: from ontology EntityType
    - aliases: alternative names
    - authority: explicit > system > inferred (never downgrades)
    - decay_condition: when to forget
    - access tracking: first_seen, last_accessed, access_count
    - status: active or decayed
    """

    def __init__(
        self,
        vault: VaultReader | None = None,
        writer: VaultWriter | None = None,
    ) -> None:
        self._vault = vault
        self._writer = writer
        self._entities: dict[str, dict[str, Any]] = {}
        self._dirty = False
        # Whether ``save()`` writes entities.json from THIS process's memory.
        # True (default, graph_backend=json): the JSON IS the source of truth.
        # False (set by KnowledgeGraph when graph.db is the source of truth,
        # 2026-08-23): entities.json is a generated EXPORT of graph.db written
        # by ``KnowledgeGraph.export_json_from_sqlite`` after the sink sync —
        # a per-process registry is only a SLICE of the graph under the
        # multiplexed deployment, and writing it would publish a partial file.
        self.json_mirror: bool = True
        # Monotonic counter bumped by every mutation that can change the
        # OUTPUT of a duplicate-entity scan (KnowledgeGraph.find_merge_proposals).
        # It is deliberately NARROWER than ``_dirty``: bump_access /
        # mark_verified / record_aggregated_mention all dirty the registry on
        # ordinary reads, and keying a cache on those would invalidate it on
        # every query — the scan's inputs are only names, aliases, types,
        # authority, status, and the embedding cache. See
        # ``proposal_version`` for the read side and the drift guard in
        # tests/unit/memory/test_merge_proposal_cache.py, which fails CI if a
        # new write path touches _entities / _embedding_cache without bumping.
        self._proposal_version = 0
        # Infrastructure-name blocklist (lowercase canonical forms). Names of
        # the SYSTEM'S OWN containers ("KB main", "wiki", …) that operational
        # reports mention constantly — never knowledge entities. Injected by
        # KnowledgeGraph from graph-scan.yaml `infrastructure_entities`
        # (Rule 12: vocabulary lives in skill YAML, engine only enforces).
        self._infra_blocklist: frozenset[str] = frozenset()

        # Structural junk-name classifier, injected by KnowledgeGraph
        # (2026-07-06 epistemic audit). ``add_triple`` gates its own names, but
        # direct ``registry.add`` callers (finance, imports, file-scan,
        # SystemBridge) bypassed it — so the gate lives HERE, at the one
        # chokepoint every writer shares. None until wired (fresh registries
        # with no graph stay permissive, preserving pre-audit behavior).
        self._junk_checker: Callable[[str], bool] | None = None

        # Indexes for fast lookup
        self._name_index: dict[str, str] = {}   # lowercase name -> slug
        self._alias_index: dict[str, str] = {}   # lowercase alias -> slug
        # F3 collision demotion: an alias claimed by 2+ DISTINCT entities is
        # ambiguous — resolving it would be a silent wrong-merge (measured:
        # 'skill' → 188 slugs). Such keys are removed from _alias_index and
        # recorded here so a later same-key write can't resurrect them. The
        # invariant is: a key in _ambiguous_aliases is NEVER in _alias_index,
        # so resolve()'s Tier-2 membership test skips it with no extra check.
        self._ambiguous_aliases: set[str] = set()

        # Reentrant lock guards every read and write of the shared state
        # (_entities / _name_index / _alias_index / _embedding_cache / _dirty).
        # The knowledge-graph build runs in a ThreadPoolExecutor while KB
        # ingest + chat entity extraction call add()/resolve() from the main
        # event loop and other worker tasks; without this lock iteration and
        # mutation race, producing "dictionary changed size during iteration"
        # that kills the background graph build permanently. RLock (not Lock)
        # because add() calls resolve() and merge() calls _rebuild_indexes.
        self._lock = threading.RLock()

        # Embedding-based dedup (Tier 4 resolution).
        # Injected post-hoc: ``registry._embedder = vault_embeddings._get_model()``
        # When set, resolve() uses cosine similarity as a final fallback
        # after string-based tiers fail. This catches paraphrases,
        # abbreviations, and name permutations that SequenceMatcher misses.
        self._embedder: object | None = None
        self._embedding_cache: dict[str, Any] = {}  # slug -> embedding vector
        # Injected post-hoc by main.py (settings.graph_db_path) — enables the
        # persistent entity_embeddings cache (F1). None → persistence is a
        # silent no-op (tests, minimal installs).
        self._graph_db_path: object | None = None
        # Optional shared EmbeddingQueryCache (P1.4). Injected post-hoc
        # by main.py: ``registry._query_cache = embedding_query_cache``.
        # When wired, name-resolution embed calls short-circuit through
        # the cache before hitting Ollama. None preserves legacy path.
        self._query_cache: Any | None = None
        # Circuit breaker: when embedding calls fail (Ollama slow/unreachable),
        # skip the embedding tier for the rest of the process lifetime rather
        # than blocking every entity resolution on 40-second cold-start calls.
        # Reset only by service restart — deliberately NOT time-based because
        # a thrashing cold-start that recovers on retry N is still worse than
        # deterministic FTS-only behavior. The user can re-enable by restarting
        # after warming up the embedding model.
        self._embedding_disabled: bool = False
        # Tier 4 (SequenceMatcher) disable flag — mirrors _embedding_disabled.
        # Set by callers that resolve thousands of names in a tight loop where
        # Tier 4's O(entities × name_length²) cost would saturate CPU for
        # minutes producing no progress. The historical pathology: incremental
        # graph build's _project_wikilink_index calls resolve() ~50 × 2600
        # = 132K times against a 7000-entity registry; each Tier 4 call does
        # 14K+ SequenceMatcher.ratio() comparisons; CPU pinned at 100%, no
        # progress, no log lines, indistinguishable from a deadlock.
        # Tier 1 (exact slug) and Tier 2 (alias index) are O(1) and remain
        # active — they handle every wikilink that was successfully resolved
        # in the original scan, which is all the projection cares about.
        self._fuzzy_disabled: bool = False
        # Cap the per-call cache-refresh batch size. At 3766 entities a full
        # refresh hits Ollama with one giant batch that takes minutes to return
        # cold. Capping at N means first resolve embeds N entities, next N
        # entities get embedded on next resolve, etc — no single call ever
        # blocks the event loop for more than ~1× single-embed latency.
        self._embedding_batch_cap: int = 50

    # ── Proposal-scan versioning ──

    def _bump_proposal_version(self) -> None:
        """Record that a duplicate-scan input changed. Callers hold ``_lock``
        (RLock — nested acquisition from add()/merge() is safe).

        Bump from any path that adds, removes, renames, retypes, re-aliases,
        re-authorities, or decays an entity, and from any path that adds to /
        evicts from the embedding cache. Do NOT bump for access or
        verification bookkeeping — those fields are not scan inputs, and
        bumping on them would defeat the cache entirely.
        """
        with self._lock:
            self._proposal_version += 1

    @property
    def proposal_version(self) -> int:
        """Monotonic version of the duplicate-scan inputs.

        Consumers cache an expensive derived result (the O(n²) pairwise
        cosine scan in ``KnowledgeGraph.find_merge_proposals``) against this
        value and recompute only when it moves. Never persisted: a fresh
        process starts at 0 and computes once, which is correct — the cache
        is per-process and in-memory.
        """
        with self._lock:
            return self._proposal_version

    def load(self) -> int:
        """Load entities from vault JSON. Returns count loaded.

        After loading entities.json, attempts to load the persisted
        ``_name_index`` + ``_alias_index`` snapshot from
        :data:`_ENTITY_INDEXES_PATH` (Sprint γ.3, 2026-05-15). When that
        snapshot is fresh (matches entity_count and schema_version), we
        skip ``_rebuild_indexes()``. On any failure — missing file,
        corrupt JSON, version mismatch, entity_count drift — we fall
        back to the legacy rebuild path. Behavior is byte-identical to
        the pre-snapshot path when the snapshot is absent or stale.
        """
        if not self._vault:
            return 0

        if not self._vault.exists(_ENTITIES_PATH):
            return 0

        try:
            path = self._vault.paths.resolve(_ENTITIES_PATH) if self._vault.paths else self._vault._vault_dir / _ENTITIES_PATH
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
            with self._lock:
                self._entities = data
                count = len(self._entities)
                # Try the fast path first: load persisted indexes when the
                # snapshot is fresh for the entity_count we just read.
                if not self._load_indexes_locked(expected_count=count):
                    self._rebuild_indexes()
                self._bump_proposal_version()
            log.debug("EntityRegistry: loaded %d entities", count)
            return count
        except Exception as e:
            log.warning("EntityRegistry: failed to load entities.json: %s", e)
            with self._lock:
                self._entities = {}
                self._bump_proposal_version()
            return 0

    def load_from_records(self, entities: dict[str, dict]) -> int:
        """Load entities from pre-fetched records instead of entities.json
        (SQL-primary boot path, Phase 1 slice 4b). ``entities`` is
        ``slug -> entity dict`` reconstructed losslessly from ``graph.db``.

        Rebuilds the name/alias indexes from scratch — no snapshot fast-path,
        because the SQL load is authoritative and small relative to boot cost.
        Returns the count loaded. **Fail-soft**: on any error the registry is
        left empty and 0 is returned, so the caller falls back to ``load()``
        (the JSON path) cleanly.
        """
        try:
            with self._lock:
                self._entities = dict(entities) if isinstance(entities, dict) else {}
                count = len(self._entities)
                self._rebuild_indexes()
                self._bump_proposal_version()
            log.debug("EntityRegistry: loaded %d entities from SQL records", count)
            return count
        except Exception as e:
            log.warning("EntityRegistry: load_from_records failed: %s", e)
            with self._lock:
                self._entities = {}
                self._bump_proposal_version()
            return 0

    def save(self) -> None:
        """Persist entities to vault JSON.

        Also persists the index snapshot to :data:`_ENTITY_INDEXES_PATH`
        in the same write window so a future :meth:`load` can skip
        ``_rebuild_indexes()``. Index save is best-effort: a failure
        never breaks the entities.json write or raises to the caller —
        the next boot just falls back to the rebuild path.
        """
        if not self._writer:
            return
        if not self.json_mirror:
            # graph.db is the source of truth; the JSON export is generated
            # from it (KnowledgeGraph.export_json_from_sqlite). Clear the flag
            # so callers see the save as done — durability comes from the
            # graph.db delta sync the flusher runs on this same dirty signal.
            with self._lock:
                self._dirty = False
            return
        # Serialize under lock to prevent iteration during mutation; then
        # release the lock before doing vault I/O so a slow write doesn't
        # block resolve() / add() for seconds.
        with self._lock:
            if not self._dirty:
                return
            entities_json = json.dumps(self._entities, separators=(",", ":"), ensure_ascii=False)
            indexes_json = self._serialize_indexes_locked(entity_count=len(self._entities))
            self._dirty = False
            count = len(self._entities)
        # Internal bookkeeping write — the graph state is a side effect of
        # higher-level decisions (chat turn entity extraction, KB ingest,
        # dream phases, memory consolidation). Those callers gate their
        # own contract checks; here we declare trusted persistence so the
        # VaultWriter runtime guard passes regardless of caller scope.
        self._writer.write(_ENTITIES_PATH, entities_json, trust_reason="graph_persist")
        # Index snapshot — Sprint γ.3 Phase 1. Best-effort: a broken
        # snapshot write never propagates because the next boot rebuilds
        # the indexes from entities.json regardless.
        try:
            self._writer.write(_ENTITY_INDEXES_PATH, indexes_json, trust_reason="graph_persist")
        except Exception:
            log.debug("EntityRegistry: index snapshot write failed", exc_info=True)
        log.info("EntityRegistry: saved %d entities", count)

    def _serialize_indexes_locked(self, *, entity_count: int) -> str:
        """Serialize ``_name_index`` + ``_alias_index`` for on-disk snapshot.

        Caller must hold ``self._lock``. Schema-versioned so future
        shape changes invalidate stale files via ``_load_indexes_locked``'s
        version check. ``entity_count`` is the load-time validation key —
        if entities.json grows or shrinks out-of-band, the snapshot is
        considered stale and rebuilt.
        """
        payload = {
            "schema_version": _ENTITY_INDEXES_SCHEMA_VERSION,
            "entity_count": entity_count,
            "saved_at": _now_iso(),
            "name_index": dict(self._name_index),
            "alias_index": dict(self._alias_index),
            # Persist the demotion set (F3) so a snapshot reload can't
            # re-resolve an ambiguous alias before the next full rebuild.
            "ambiguous_aliases": sorted(self._ambiguous_aliases),
        }
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)

    def _load_indexes_locked(self, *, expected_count: int) -> bool:
        """Populate ``_name_index`` + ``_alias_index`` from on-disk snapshot.

        Caller must hold ``self._lock``. Returns True iff the snapshot
        was loaded successfully (caller can skip ``_rebuild_indexes``).
        Every failure path returns False silently so the caller falls
        back to the rebuild — no warning spam on fresh vaults that
        legitimately have no snapshot yet.

        Validation order (failure on any returns False, in-memory indexes
        left empty so the caller's rebuild starts from a clean slate):

        1. Vault is wired AND file exists
        2. JSON parses without raising
        3. Top-level is a dict
        4. ``schema_version`` matches :data:`_ENTITY_INDEXES_SCHEMA_VERSION`
        5. ``entity_count`` matches ``expected_count`` (entities.json drift)
        6. ``name_index`` and ``alias_index`` are dicts with string keys/values
        """
        if not self._vault:
            return False
        if not self._vault.exists(_ENTITY_INDEXES_PATH):
            return False

        try:
            path = self._vault.paths.resolve(_ENTITY_INDEXES_PATH) if self._vault.paths else self._vault._vault_dir / _ENTITY_INDEXES_PATH
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except Exception:
            log.debug("EntityRegistry: index snapshot unreadable, will rebuild", exc_info=True)
            return False

        if not isinstance(data, dict):
            return False
        if data.get("schema_version") != _ENTITY_INDEXES_SCHEMA_VERSION:
            return False
        if data.get("entity_count") != expected_count:
            return False

        name_index = data.get("name_index")
        alias_index = data.get("alias_index")
        if not isinstance(name_index, dict) or not isinstance(alias_index, dict):
            return False

        # Coerce + validate every entry. A single bad row falls back to
        # rebuild rather than silently corrupting the registry. The cost
        # is one Python pass over the entries; the rebuild it skips is
        # the same shape, so net cost is the dominant of (validate, rebuild).
        new_name: dict[str, str] = {}
        for key, value in name_index.items():
            if not isinstance(key, str) or not isinstance(value, str):
                return False
            new_name[key] = value
        new_alias: dict[str, str] = {}
        for key, value in alias_index.items():
            if not isinstance(key, str) or not isinstance(value, str):
                return False
            new_alias[key] = value

        # Cross-check: every indexed slug must reference an entity that
        # actually exists in self._entities (otherwise a stale snapshot
        # would happily resolve names to deleted slugs). One drift here
        # invalidates the whole snapshot — rebuild path is cheap and
        # always produces a consistent answer.
        for slug in new_name.values():
            if slug not in self._entities:
                return False
        for slug in new_alias.values():
            if slug not in self._entities:
                return False

        # Restore the demotion set (F3). Defensive: any non-str is dropped, and
        # a stray entry that also appears in the alias index (shouldn't happen —
        # the two are disjoint by construction) is removed from the index so the
        # invariant "ambiguous ⟹ not resolving" holds even for a hand-edited file.
        raw_ambiguous = data.get("ambiguous_aliases")
        new_ambiguous: set[str] = set()
        if isinstance(raw_ambiguous, list):
            for a in raw_ambiguous:
                if isinstance(a, str) and a:
                    new_ambiguous.add(a)
                    new_alias.pop(a, None)

        self._name_index = new_name
        self._alias_index = new_alias
        self._ambiguous_aliases = new_ambiguous
        return True

    def _index_alias(self, alias: str, slug: str) -> None:
        """Add an ``alias.lower() -> slug`` mapping, collision-aware (F3).

        Caller must hold ``self._lock``. An alias already claimed by a
        DIFFERENT entity is ambiguous: it is demoted to non-resolving (removed
        from ``_alias_index``, recorded in ``_ambiguous_aliases``) rather than
        overwriting the previous winner. A same-slug re-write is idempotent.
        Empty/whitespace aliases are ignored (they'd collide with everything).
        Collisions self-correct on the next full ``_rebuild_indexes``.
        """
        key = (alias or "").lower().strip()
        if not key:
            return
        if key in self._ambiguous_aliases:
            return
        prev = self._alias_index.get(key)
        if prev is not None and prev != slug:
            self._ambiguous_aliases.add(key)
            del self._alias_index[key]
            return
        self._alias_index[key] = slug

    def _rebuild_indexes(self) -> None:
        """Rebuild name and alias indexes from entity data.

        Caller must hold self._lock (internal helper — already invoked from
        load() / merge() / add() which take the lock themselves).
        """
        self._name_index.clear()
        self._alias_index.clear()
        self._ambiguous_aliases.clear()
        for slug, ent in self._entities.items():
            name_lower = ent["canonical_name"].lower()
            self._name_index[name_lower] = slug
            for alias in ent.get("aliases", []):
                self._index_alias(alias, slug)

    # ── Resolution ──

    def resolve(self, name: str) -> str | None:
        """Resolve an entity name to its slug. Four-tier matching.

        1. Exact slug or canonical name (case-insensitive) — O(1)
        2. Alias match (via index) — O(1)
        3. Embedding similarity (cosine ≥ 0.82) — semantic match that
           catches abbreviations ("J. Smith" → "John Smith"), name
           permutations ("Chen, Sarah" → "Sarah Chen"), and paraphrases.
           Primary fuzzy tier when embedder is available.
        4. SequenceMatcher (≥ 0.92) — character-level fallback when
           embedder is unavailable (test fixtures, Ollama offline,
           embedding model not pulled). Hardened 2026-04-17 to 0.92
           to avoid false-positive merges between distinct entities.
        """
        name = _sanitize_name(name)
        if not name:
            return None
        name_lower = name.lower().strip()
        slug = _slugify(name)

        with self._lock:
            # Tier 1: exact slug
            if slug in self._entities:
                return slug

            # Tier 1b: exact canonical name (via index)
            if name_lower in self._name_index:
                return self._name_index[name_lower]

            # Tier 2: alias (via index)
            if name_lower in self._alias_index:
                return self._alias_index[name_lower]

        # Tier 3: embedding similarity (primary fuzzy tier). Released the
        # lock before the LLM call so a slow Ollama embed doesn't block
        # other resolves — _resolve_by_embedding reacquires it around
        # the cache iteration itself.
        if len(name) > 3 and self._embedder is not None:
            try:
                match = self._resolve_by_embedding(name)
                if match is not None:
                    return match
            except Exception:
                log.debug("Embedding resolution failed", exc_info=True)

        # Tier 4: SequenceMatcher fallback. Under the lock to prevent
        # mid-iteration mutation from the graph-build thread. Skipped
        # when ``_fuzzy_disabled`` is set — see flag docstring above
        # for the runaway-loop pathology this guards against.
        if len(name) > 5 and not self._fuzzy_disabled:
            with self._lock:
                best_score = 0.0
                best_slug = None
                best_candidate = ""
                query_counts = Counter(name_lower)

                def _fuzzy_score(candidate: str) -> float | None:
                    """Return an exact ratio only when it can still win.

                    ``real_quick_ratio`` and ``quick_ratio`` are documented
                    upper bounds for ``ratio``.  Applying them first preserves
                    the resolver's result while avoiding the expensive dynamic
                    match for candidates that cannot reach the acceptance
                    floor (or cannot beat an already accepted match).
                    """
                    required = _SEQUENCE_RESOLVE if best_score < _SEQUENCE_RESOLVE else best_score
                    total_len = len(name_lower) + len(candidate)
                    upper = (2.0 * min(len(name_lower), len(candidate)) / total_len) if total_len else 1.0
                    if upper < required or (best_score >= _SEQUENCE_RESOLVE and upper <= best_score):
                        return None
                    matches = sum(
                        min(query_counts.get(char, 0), count)
                        for char, count in _character_counts(candidate)
                    )
                    upper = (2.0 * matches / total_len) if total_len else 1.0
                    if upper < required or (best_score >= _SEQUENCE_RESOLVE and upper <= best_score):
                        return None
                    return SequenceMatcher(None, name_lower, candidate).ratio()

                for s, ent in self._entities.items():
                    canon = ent["canonical_name"].lower()
                    score = _fuzzy_score(canon)
                    if score is not None and score > best_score:
                        best_score = score
                        best_slug = s
                        best_candidate = canon
                    for alias in ent.get("aliases", []):
                        al = alias.lower()
                        # F3: an alias demoted for collision must not resolve via
                        # the fuzzy tier either — it stays in the entity's alias
                        # LIST (for display) but is barred from resolution, or a
                        # 6+ char generic alias would silently wrong-match here
                        # exactly the way Tier 2 was fixed to prevent.
                        if al.strip() in self._ambiguous_aliases:
                            continue
                        score = _fuzzy_score(al)
                        if score is not None and score > best_score:
                            best_score = score
                            best_slug = s
                            best_candidate = al
                if best_score >= _SEQUENCE_RESOLVE and best_slug:
                    # Guard: names differing only in digits are distinct
                    # entities (Entity0 vs Entity1, Version2 vs Version3).
                    if not _differs_only_in_digits(name_lower, best_candidate):
                        return best_slug

        return None

    def _resolve_by_embedding(
        self, name: str, min_score: float = _EMBEDDING_RESOLVE,
    ) -> str | None:
        """Resolve via cosine similarity on entity name embeddings.

        Embeds the query name and compares against cached embeddings of
        all canonical names + aliases. Returns the slug of the best
        match above *min_score*, or None.

        Concurrency-safe: snapshots the cache before iterating so parallel
        writes from the graph-build thread don't raise
        "dictionary changed size during iteration". Circuit breaker
        (``_embedding_disabled``) trips on first embed failure to avoid
        40-second cold-start stalls on every resolve.
        """
        import math

        model = self._embedder
        with self._lock:
            if model is None or not self._entities or self._embedding_disabled:
                return None

        # Event-loop safety: refuse to run a blocking HTTP embed call from the
        # main asyncio loop. The circuit breaker is NOT tripped — this is a
        # "skip this tier for this caller" decision, not a permanent embed
        # failure. Graph-build callers run in a pool executor and pass this
        # check; chat / ingest / API callers on the main loop fall back to
        # string tiers (which are fast and pure Python).
        if _on_async_event_loop():
            return None

        # P1.4: short-circuit through the shared embedding query cache
        # when wired. Same-name resolves (which fire repeatedly during
        # ingest as the same entity appears in multiple chunks) become
        # microsecond cache hits instead of Ollama round-trips.
        query_cache = self._query_cache
        cached_emb: list[float] | None = None
        if query_cache is not None:
            try:
                cached_emb = query_cache.get_or_embed(model, name)
            except Exception:
                log.debug(
                    "EntityRegistry: query cache failed, falling through",
                    exc_info=True,
                )
                cached_emb = None

        if cached_emb is not None:
            query_emb = [float(x) for x in cached_emb]
        else:
            try:
                query_emb = [float(x) for x in list(model.embed([name]))[0]]
            except Exception:
                # First embed failure trips the breaker — further calls would
                # time out identically and block every resolve for ~40s each.
                with self._lock:
                    self._embedding_disabled = True
                log.info(
                    "EntityRegistry: embedding tier disabled for this process "
                    "(query embed failed — Ollama not reachable or model not pulled). "
                    "Resolution falls back to string tiers.",
                )
                return None
        query_sq = sum(x * x for x in query_emb)
        if query_sq < 1e-18:
            return None
        query_norm = math.sqrt(query_sq)

        self._refresh_embedding_cache()

        best_score = 0.0
        best_slug = None
        # Hold the lock across the cache iteration. Pure arithmetic, so
        # contention is minimal; prevents the build thread from mutating
        # _embedding_cache mid-scan (which crashed resolve today at 17:21).
        with self._lock:
            for slug, emb in self._embedding_cache.items():
                emb_list = list(emb) if not isinstance(emb, list) else emb
                if len(emb_list) != len(query_emb):
                    continue
                emb_sq = 0.0
                dot = 0.0
                for a, b in zip(query_emb, emb_list, strict=False):
                    dot += a * float(b)
                    emb_sq += float(b) * float(b)
                if emb_sq < 1e-18:
                    continue
                score = dot / (query_norm * math.sqrt(emb_sq))
                if score > best_score:
                    best_score = score
                    best_slug = slug

        if best_score >= min_score and best_slug:
            log.debug(
                "Embedding resolved '%s' -> '%s' (score=%.3f)",
                name, best_slug, best_score,
            )
            return best_slug
        return None

    def rank_by_embedding(
        self,
        query_emb: list[float],
        *,
        top_k: int = 5,
        min_score: float = 0.3,
    ) -> list[tuple[str, float]]:
        """Rank CACHED entities by cosine similarity to *query_emb* (J4).

        The read half of the F1 embedding cache: callers embed ONE query
        text and rank against the persisted per-slug vectors — never
        re-embedding the registry (the pre-J4 ``resolve_by_description``
        embedded all ~9K entity handles per call, which blew the J1 layer
        budget and silently dropped the whole graph layer each turn).
        Entities not yet cached simply don't participate this call; the
        F1 backfill converges coverage. Returns ``[(slug, score), ...]``
        best-first, floored at *min_score*, capped at *top_k*. Pure read;
        never raises.
        """
        try:
            qv = [float(x) for x in query_emb]
        except (TypeError, ValueError):
            return []
        q_sq = sum(v * v for v in qv)
        if q_sq <= 1e-18:
            return []
        q_norm = math.sqrt(q_sq)

        scored: list[tuple[str, float]] = []
        with self._lock:
            for slug, emb in self._embedding_cache.items():
                emb_list = list(emb) if not isinstance(emb, list) else emb
                if len(emb_list) != len(qv):
                    continue
                dot = 0.0
                e_sq = 0.0
                for a, b in zip(qv, emb_list, strict=False):
                    fb = float(b)
                    dot += a * fb
                    e_sq += fb * fb
                if e_sq <= 1e-18:
                    continue
                score = dot / (q_norm * math.sqrt(e_sq))
                if score >= min_score:
                    scored.append((slug, score))
        scored.sort(key=lambda t: -t[1])
        return scored[: max(1, top_k)]

    def _refresh_embedding_cache(self) -> None:
        """Rebuild embedding cache for entities not yet cached.

        Capped at ``_embedding_batch_cap`` per call. With thousands of
        entities and a cold-start Ollama model, an uncapped batch would
        block resolution for minutes on first call. Capped means we amortize
        the cache fill across many resolves — each call embeds a small batch
        while still making progress. Ambiguous placeholders are excluded
        (they are resolution outputs, never targets).
        """
        model = self._embedder
        with self._lock:
            if model is None or self._embedding_disabled:
                return

        # Event-loop safety: same rule as _resolve_by_embedding. Skipping is
        # safe — the cache fills opportunistically from off-loop callers
        # (graph build, explicit warm-up) and resolves on-loop gracefully
        # miss the embedding tier rather than blocking the loop for seconds.
        if _on_async_event_loop():
            return

        with self._lock:
            # Collect texts to embed (canonical name + aliases, one per slug).
            # Under the lock so we can iterate self._entities + self._embedding_cache
            # without racing the graph-build thread.
            to_embed: list[tuple[str, str]] = []  # (slug, text)
            for slug, ent in self._entities.items():
                if slug in self._embedding_cache:
                    continue
                # Combine canonical name + aliases into one embedding text
                parts = [ent["canonical_name"]]
                parts.extend(ent.get("aliases", [])[:3])  # cap aliases
                to_embed.append((slug, " | ".join(parts)))
                if len(to_embed) >= self._embedding_batch_cap:
                    break

        if not to_embed:
            return

        texts = [t[1] for t in to_embed]
        # Embed outside the lock — a slow Ollama call must not block
        # every resolver behind us for its full duration.
        try:
            embeddings = list(model.embed(texts))
        except Exception:
            # Trip the circuit breaker on the first failure so later calls
            # don't retry. Logged at INFO so the operator sees it without
            # exception spam.
            with self._lock:
                self._embedding_disabled = True
            log.info(
                "EntityRegistry: embedding cache refresh failed "
                "(Ollama not reachable or model not pulled). "
                "Falling back to string resolution tiers.",
            )
            return

        with self._lock:
            added = 0
            for (slug, _), emb in zip(to_embed, embeddings, strict=False):
                self._embedding_cache[slug] = emb
                added += 1
            if added:
                # A newly-embedded entity becomes eligible for the cosine rule
                # in find_merge_proposals, so the scan's output can change.
                self._bump_proposal_version()

    def invalidate_embedding_cache(self, slug: str | None = None) -> None:
        """Clear cached embeddings. Called after entity add/merge/delete."""
        with self._lock:
            if slug:
                evicted = self._embedding_cache.pop(slug, _MISSING) is not _MISSING
            else:
                evicted = bool(self._embedding_cache)
                self._embedding_cache.clear()
            # Bump only on a real eviction. add() invalidates the slug it just
            # created — always a miss — and that no-op must not churn the
            # version (the add itself bumps).
            if evicted:
                self._bump_proposal_version()

    # ── Persistent embedding cache (tightening F1, 2026-07-19) ────────────
    #
    # The in-memory ``_embedding_cache`` dies with the process, and this
    # stack restarts often — so the merge-proposal cosine tier only ever saw
    # whatever the last few resolves happened to warm: effectively
    # permanently cold ("the permanently-empty merge-proposal queue").
    # Rows live in graph.db's ``entity_embeddings`` (see infra/graph_db.py
    # DDL), keyed per MODEL (a model swap invalidates by mismatch) and
    # carrying the exact TEXT embedded (canonical name + first 3 aliases) so
    # a rename/re-alias makes the row stale → skipped at load → re-embedded
    # by the next backfill. Sync sqlite3 on purpose: every caller is a
    # worker thread or a to_thread offload, and graph.db is WAL.

    _EMBEDDINGS_DDL = (  # arch:deterministic — mirror of infra/graph_db.py entity_embeddings DDL
        "CREATE TABLE IF NOT EXISTS entity_embeddings ("
        " slug TEXT PRIMARY KEY, model TEXT NOT NULL, text TEXT NOT NULL,"
        " dim INTEGER NOT NULL, vec BLOB NOT NULL, updated_at TEXT NOT NULL)"
    )

    def _embedder_model_name(self) -> str | None:
        """Model identity for persisted rows. None when no embedder wired."""
        m = self._embedder
        if m is None:
            return None
        name = getattr(m, "model", None) or getattr(m, "model_name", None)
        return str(name) if name else "unknown"

    @staticmethod
    def _embed_text_for(ent: dict) -> str:
        """The exact text the cache embeds for one entity — shared by the
        backfill and the load-time staleness check so they can never drift."""
        parts = [ent.get("canonical_name", "")]
        parts.extend(ent.get("aliases", [])[:3])
        return " | ".join(parts)

    def _open_graph_db(self) -> Any | None:
        """Short-lived sync connection to graph.db, or None (fail-open)."""
        path = getattr(self, "_graph_db_path", None)
        if not path:
            return None
        import sqlite3

        try:
            con = sqlite3.connect(str(path), timeout=10.0)
            con.execute("PRAGMA busy_timeout=10000")
            con.execute(self._EMBEDDINGS_DDL)
            return con
        except Exception:
            log.debug("entity_embeddings: graph.db open failed (fail-open)", exc_info=True)
            return None

    def persist_embeddings(self, items: list[tuple[str, str, Any]]) -> int:
        """Upsert ``(slug, embedded_text, vector)`` rows. Returns rows written.

        Fail-open everywhere: no graph.db path / no embedder / any sqlite
        error → 0, never raises — persistence failing must never break the
        fill that produced the vectors.
        """
        if not items:
            return 0
        model_name = self._embedder_model_name()
        if not model_name:
            return 0
        con = self._open_graph_db()
        if con is None:
            return 0
        import struct

        now = datetime.now(UTC).isoformat()
        try:
            rows = []
            for slug, text, vec in items:
                fl = [float(x) for x in (vec if isinstance(vec, list) else list(vec))]
                if not fl:
                    continue
                rows.append((slug, model_name, text, len(fl),
                             struct.pack(f"<{len(fl)}f", *fl), now))
            if not rows:
                return 0
            con.executemany(
                "INSERT INTO entity_embeddings (slug, model, text, dim, vec, updated_at)"
                " VALUES (?,?,?,?,?,?)"
                " ON CONFLICT(slug) DO UPDATE SET model=excluded.model,"
                " text=excluded.text, dim=excluded.dim, vec=excluded.vec,"
                " updated_at=excluded.updated_at",
                rows,
            )
            con.commit()
            return len(rows)
        except Exception:
            log.debug("entity_embeddings: persist failed (fail-open)", exc_info=True)
            return 0
        finally:
            con.close()

    def load_persisted_embeddings(self, *, missing_only: bool = True) -> int:
        """Seed ``_embedding_cache`` from graph.db. Returns vectors loaded.

        Validity rules: rows for a DIFFERENT model are ignored (swap-safe);
        rows whose stored text no longer matches the entity's current
        ``_embed_text_for`` are skipped — they stay "missing", so the next
        backfill re-embeds and upserts them; rows whose slug left the
        registry (merge/delete) are pruned. Bumps the proposal version when
        anything loads, so the memoized duplicate scan recomputes. This is
        also the cross-process bridge: the scheduler's backfill persists,
        and the web process's ``find_merge_proposals`` pre-loads here.
        Fail-open: any failure returns 0 with the cache unchanged.
        """
        model_name = self._embedder_model_name()
        if not model_name:
            return 0
        con = self._open_graph_db()
        if con is None:
            return 0
        import struct

        try:
            slug_rows = con.execute(
                "SELECT slug FROM entity_embeddings WHERE model = ?", (model_name,),
            ).fetchall()
            with self._lock:
                cached = set(self._embedding_cache)
                known = set(self._entities)
            # LOADED-REGISTRY GUARD: an empty entity set means "not loaded
            # yet" (boot ordering), NOT "everything was deleted". Pruning
            # against an unpopulated baseline deleted every persisted row on
            # first deployment (live incident, 2026-07-19) — the cleanup only
            # runs when the registry demonstrably holds entities.
            if not known:
                return 0
            db_slugs = {r[0] for r in slug_rows}
            orphans = db_slugs - known
            if orphans:
                con.executemany(
                    "DELETE FROM entity_embeddings WHERE slug = ?",
                    [(s,) for s in orphans],
                )
                con.commit()
            wanted = (db_slugs - cached - orphans) if missing_only else (db_slugs - orphans)
            if not wanted:
                return 0
            loaded = 0
            wanted_list = list(wanted)
            for i in range(0, len(wanted_list), 500):
                chunk = wanted_list[i:i + 500]
                q = ",".join("?" * len(chunk))
                rows = con.execute(
                    f"SELECT slug, text, dim, vec FROM entity_embeddings"
                    f" WHERE model = ? AND slug IN ({q})",  # noqa: S608 — placeholders only
                    [model_name, *chunk],
                ).fetchall()
                staged: dict[str, list[float]] = {}
                with self._lock:
                    for slug, text, dim, blob in rows:
                        ent = self._entities.get(slug)
                        if ent is None:
                            continue
                        if text != self._embed_text_for(ent):
                            continue  # renamed/re-aliased → stale → re-embed later
                        try:
                            vec = list(struct.unpack(f"<{int(dim)}f", blob))
                        except (struct.error, TypeError, ValueError):
                            continue
                        staged[slug] = vec
                    self._embedding_cache.update(staged)
                loaded += len(staged)
            if loaded:
                self._bump_proposal_version()
                log.info(
                    "EntityRegistry: seeded %d persisted entity embeddings "
                    "(model=%s, cache now %d)",
                    loaded, model_name, len(self._embedding_cache),
                )
            return loaded
        except Exception:
            log.debug("entity_embeddings: load failed (fail-open)", exc_info=True)
            return 0
        finally:
            con.close()

    def backfill_embeddings_blocking(
        self,
        *,
        batch_size: int = 50,
        max_entities: int | None = None,
    ) -> dict:
        """Embed every registered entity that isn't yet in the cache.

        Blocking — caller MUST run via ``asyncio.to_thread`` or in a worker
        thread, NEVER on the asyncio main loop. The event-loop guard in
        ``_refresh_embedding_cache`` is bypassed here on purpose: this is
        an explicit user-triggered fill, not an opportunistic resolver
        side-effect.

        Resets the circuit breaker (``_embedding_disabled``) at the start
        — the user may have just installed Ollama or pulled the model and
        wants a fresh attempt. If the embed call fails again, the breaker
        trips as normal and the loop exits.

        Side-effect-free w.r.t. epistemic semantics: embeddings are a
        similarity lookup tool. No triple is added, removed, repointed,
        or reweighted. No status, authority, decay, or cascade is touched.
        Worst case (all batches fail): the cache is no fuller than before.

        Args:
            batch_size: number of entities to embed per round trip. Bounded
                so that a single failed call doesn't waste a huge batch.
            max_entities: hard cap on total entities scanned in this call.
                ``None`` = no cap, fill the whole registry. Useful for
                throttled / cancellable progressive runs.

        Returns:
            dict with: ``scanned`` (entities pulled into batches),
            ``embedded`` (entities successfully embedded),
            ``failed`` (entities in the failing batch when the breaker
            tripped — they're NOT cached), ``total_entities`` (registry
            size at exit), ``cached_after`` (cache size at exit),
            ``embedder_disabled`` (final state of the circuit breaker),
            ``reason`` (only on early-out: ``"no_embedder"``).
        """
        model = self._embedder
        if model is None:
            return {
                "scanned": 0,
                "embedded": 0,
                "failed": 0,
                "persisted": 0,
                "total_entities": len(self._entities),
                "cached_after": len(self._embedding_cache),
                "embedder_disabled": False,
                "reason": "no_embedder",
            }

        # Reset breaker — explicit user-triggered retry. If embeds fail
        # again, the loop trips it back on the first batch failure.
        with self._lock:
            self._embedding_disabled = False

        embedded = 0
        failed = 0
        scanned = 0
        persisted = 0
        if batch_size < 1:
            batch_size = 1

        while True:
            with self._lock:
                if max_entities is not None and scanned >= max_entities:
                    break
                # Collect next batch — entities not yet cached. Text via the
                # shared helper so the persisted-row staleness check in
                # load_persisted_embeddings compares apples to apples (F1).
                to_embed: list[tuple[str, str]] = []
                for slug, ent in self._entities.items():
                    if slug in self._embedding_cache:
                        continue
                    to_embed.append((slug, self._embed_text_for(ent)))
                    if len(to_embed) >= batch_size:
                        break

            if not to_embed:
                break

            # Respect max_entities even mid-batch.
            if max_entities is not None:
                remaining = max_entities - scanned
                if remaining < len(to_embed):
                    to_embed = to_embed[:remaining]
                if not to_embed:
                    break

            scanned += len(to_embed)
            texts = [t[1] for t in to_embed]
            try:
                # Embed outside the lock — Ollama latency is real.
                embeddings = list(model.embed(texts))
            except Exception as exc:
                # Trip the breaker so subsequent resolvers don't all stall
                # for the same reason.
                log.info(
                    "EntityRegistry: backfill embed batch failed: %s", exc,
                )
                failed += len(to_embed)
                with self._lock:
                    self._embedding_disabled = True
                break

            with self._lock:
                for (slug, _), emb in zip(to_embed, embeddings, strict=False):
                    self._embedding_cache[slug] = emb
                    embedded += 1
                if to_embed:
                    self._bump_proposal_version()

            # F1 — persist the batch (outside the lock; sqlite latency must
            # not serialize resolvers). Fail-open: a persistence failure
            # never interrupts the fill.
            persisted += self.persist_embeddings([
                (slug, text, emb)
                for (slug, text), emb in zip(to_embed, embeddings, strict=False)
            ])

        return {
            "scanned": scanned,
            "embedded": embedded,
            "failed": failed,
            "persisted": persisted,
            "total_entities": len(self._entities),
            "cached_after": len(self._embedding_cache),
            "embedder_disabled": self._embedding_disabled,
        }

    # ── CRUD ──

    def add(
        self,
        name: str,
        entity_type: str | EntityType = EntityType.THING,
        authority: str = "inferred",
        aliases: list[str] | None = None,
        decay_condition: str = "when:unaccessed:90d",
    ) -> str:
        """Add or update an entity. Returns the slug.

        If entity exists: merges aliases, upgrades authority (never downgrades),
        updates entity_type if more specific.
        """
        # Sanitize name first — reject embedded newlines, markdown markers,
        # and control-only junk. This is the single chokepoint for every
        # entity write; callers that pass garbage get an empty slug back
        # and nothing is stored.
        name = _sanitize_name(name)
        if not name:
            return ""
        # Infrastructure chokepoint: the system's own container names never
        # become knowledge entities (they'd become mega-hubs via co-mentions
        # in every briefing/EOD/memory report).
        if name.strip().lower() in self._infra_blocklist:
            return ""

        # Structural junk chokepoint (2026-07-06 epistemic audit): reject
        # value-shaped names (dates, currency amounts, pronouns, template
        # placeholders, stringified collections, sentence fragments) BEFORE a
        # slug is minted. Protects the ~14 direct ``registry.add`` callers that
        # bypass ``add_triple``'s gate. No-op when unwired (checker is None).
        if self._junk_checker is not None:
            try:
                if self._junk_checker(name):
                    log.debug("registry.add: rejected junk name %r", name)
                    return ""
            except Exception:
                log.debug("registry.add: junk checker raised (non-fatal)", exc_info=True)

        # Comma-descriptor strip: catches the LLM extraction error where
        # a role/description gets glued to a proper-noun head with a
        # comma — "Erasmo Zuleta, gobernador de Córdoba" gets stripped
        # to "Erasmo Zuleta" while the original full string is seeded
        # as an alias so prior queries still resolve. Conservative — only
        # fires when the post-comma segment starts with a lowercase
        # letter AND neither part contains another comma. Preserves
        # legitimate names like "University of California, Berkeley" and
        # "Smith, John". This is the deterministic safety net behind the
        # skill-driven Name Purity rule (kb-ingest, memory-consolidate,
        # memory-dream-light/deep/rem). See ``strip_comma_descriptor``.
        clean_name, original_full = _strip_comma_descriptor(name)
        comma_descriptor_alias = ""
        if original_full and clean_name and clean_name != name:
            log.debug(
                "Entity name normalized: '%s' -> '%s' (comma-descriptor stripped; "
                "original preserved as alias)",
                original_full, clean_name,
            )
            name = clean_name
            comma_descriptor_alias = original_full

        # Cross-language canonicalization (spec v1.1 item 6):
        # If the caller passes a non-English form of a known canonical entity
        # (e.g. "Стокгольм", "北京"), swap to the English canonical name so
        # the slug stays ASCII-safe, and remember the foreign form as an
        # alias to seed below.
        _was_non_canonical_alias = False
        try:
            from agntspace.infra.language import canonical_from_alias
            canonical = canonical_from_alias(name)
            if canonical and canonical != name:
                name = canonical
                _was_non_canonical_alias = True
        except Exception:
            pass

        # Normalize entity_type
        if isinstance(entity_type, str):
            etype = resolve_entity_type(entity_type)
        else:
            etype = entity_type

        existing = self.resolve(name)
        now = _now_iso()

        # If the comma-descriptor strip fired AND the canonical short form
        # already exists in the registry, fold the original full string
        # into the existing entity's aliases instead of dropping it.
        merge_aliases = list(aliases or [])
        if comma_descriptor_alias and comma_descriptor_alias not in merge_aliases:
            merge_aliases.append(comma_descriptor_alias)

        # RLock is reentrant — resolve() / _merge_existing() can safely
        # reacquire. Holding the lock across the whole block ensures the
        # slug-collision counter below doesn't race with a concurrent add().
        with self._lock:
            if existing:
                return self._merge_existing(existing, etype, authority, merge_aliases, now)

            # New entity
            slug = _slugify(name)
            base_slug = slug
            counter = 2
            while slug in self._entities:
                slug = f"{base_slug}-{counter}"
                counter += 1

            # Cross-language alias seeding (spec §19 item 6):
            # If `name` is a known canonical entity (or a known alias), auto-add
            # all cross-language forms so "Stockholm" / "Стокгольм" / "斯德哥尔摩"
            # all resolve to the same slug.
            seeded_aliases: list[str] = list(aliases or [])
            # Preserve the pre-strip full string as an alias so prior
            # queries / extractions that used the long form still resolve
            # to this slug. Insert ahead of cross-language forms so the
            # original spelling stays first in the alias list.
            if comma_descriptor_alias and comma_descriptor_alias not in seeded_aliases:
                seeded_aliases.append(comma_descriptor_alias)
            try:
                from agntspace.infra.language import (
                    canonical_from_alias,
                    cross_language_aliases,
                )
                canonical = canonical_from_alias(name) or name
                extra = cross_language_aliases(canonical)
                # If the user passed a non-English form, also add the canonical
                # English form as an alias so lookup works from any direction.
                if canonical != name and canonical not in seeded_aliases:
                    seeded_aliases.append(canonical)
                for form in extra:
                    if form and form != name and form not in seeded_aliases:
                        seeded_aliases.append(form)
            except Exception:
                pass

            self._entities[slug] = {
                "canonical_name": name,
                "entity_type": etype.value,
                "aliases": seeded_aliases,
                "authority": authority,
                "decay_condition": decay_condition,
                "first_seen": now,
                "last_accessed": now,
                "access_count": 0,
                "status": "active",
            }

            # Update indexes
            self._name_index[name.lower()] = slug
            for alias in seeded_aliases:
                self._index_alias(alias, slug)

            self._dirty = True
            self._bump_proposal_version()
            self.invalidate_embedding_cache(slug)
            return slug

    def _merge_existing(
        self,
        slug: str,
        entity_type: EntityType,
        authority: str,
        aliases: list[str] | None,
        now: str,
    ) -> str:
        """Merge new data into an existing entity.

        Caller must hold ``self._lock`` — invoked from ``add()`` which already
        holds it. RLock is reentrant so nested acquisition is safe; we declare
        the invariant so future refactors don't accidentally bypass the lock.
        """
        ent = self._entities[slug]

        # Merge aliases
        if aliases:
            current_aliases = set(ent.get("aliases", []))
            new_aliases = set(aliases) - current_aliases
            if new_aliases:
                current_aliases.update(new_aliases)
                ent["aliases"] = sorted(current_aliases)
                for alias in new_aliases:
                    self._index_alias(alias, slug)

        # Upgrade authority (never downgrade)
        auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
        if auth_rank.get(authority, 0) > auth_rank.get(ent.get("authority", "inferred"), 0):
            ent["authority"] = authority

        # Upgrade entity_type if more specific (THING -> specific type)
        current_type = resolve_entity_type(ent.get("entity_type", "thing"))
        if current_type == EntityType.THING and entity_type != EntityType.THING:
            ent["entity_type"] = entity_type.value

        # Track re-encounters separately from query access.
        # Entity dedup (re-adding same entity) should NOT bump last_accessed —
        # that defeats unaccessed decay. last_accessed is only set by
        # bump_access() which is called from actual query paths.
        ent["last_encountered"] = now
        self._dirty = True
        self._bump_proposal_version()
        self.invalidate_embedding_cache(slug)
        return slug

    def get(self, slug: str) -> dict | None:
        """Get entity data by slug."""
        with self._lock:
            return self._entities.get(slug)

    def get_name(self, slug: str | None) -> str:
        """Get display name for a slug. Returns '?' if not found."""
        if not slug:
            return "?"
        with self._lock:
            ent = self._entities.get(slug)
            return ent["canonical_name"] if ent else slug

    def get_type(self, slug: str) -> EntityType:
        """Get the EntityType for a slug."""
        with self._lock:
            ent = self._entities.get(slug)
            if not ent:
                return EntityType.THING
            return resolve_entity_type(ent.get("entity_type", "thing"))

    def retype_entity(self, slug: str, new_type: str, *, reason: str = "") -> dict | None:
        """Correct an entity's type — the ONLY supported entity_type mutation.

        The routine write path (``_merge_existing``) is deliberately write-once
        (THING -> specific only) so ordinary re-encounters never flip a settled
        type. But the pre-2026-05-01 compile person-default bug froze ~210
        entities as ``person`` (dam failures, sailboats, Swedish common nouns,
        citations) with NO correction path anywhere — the 2026-07-06 audit's
        CRITICAL "entity_type is write-once, every mistype permanent" gap. This
        method is that correction path: an explicit, reversible retype driven
        by a human/agent decision, not by the merge heuristic.

        The prior type is appended to a ``retype_log`` on the entity so the
        change is auditable and reversible (pass the old type back to undo).
        ``new_type`` is validated through ``resolve_entity_type`` (unknown ->
        THING) so the schema can never be violated. Marks the registry dirty +
        invalidates the entity's embedding (its type is part of its
        textualization); the caller persists via ``save()``.

        Returns ``{slug, name, old_type, new_type, changed}`` or ``None`` if the
        slug is unknown. ``changed=False`` when the type already matches (no-op).
        """
        resolved = resolve_entity_type(new_type)
        with self._lock:
            ent = self._entities.get(slug)
            if ent is None:
                return None
            old_type = ent.get("entity_type", "thing")
            name = ent.get("canonical_name", slug)
            if old_type == resolved.value:
                return {"slug": slug, "name": name, "old_type": old_type,
                        "new_type": resolved.value, "changed": False}
            ent["entity_type"] = resolved.value
            ent.setdefault("retype_log", []).append(
                {"from": old_type, "to": resolved.value, "at": _now_iso(), "reason": reason}
            )
            self._dirty = True
            self._bump_proposal_version()
            self.invalidate_embedding_cache(slug)
            return {"slug": slug, "name": name, "old_type": old_type,
                    "new_type": resolved.value, "changed": True}

    def bump_access(self, slug: str) -> None:
        """Record that an entity was accessed (for relevance decay tracking)."""
        with self._lock:
            ent = self._entities.get(slug)
            if ent:
                ent["last_accessed"] = _now_iso()
                ent["access_count"] = ent.get("access_count", 0) + 1
                self._dirty = True

    def mark_verified(self, slug: str) -> None:
        """Record that an entity was epistemically verified (not just accessed).

        Verification events: user approval, authority upgrade, triple re-confirmation.
        This is distinct from bump_access which tracks reads.
        """
        with self._lock:
            ent = self._entities.get(slug)
            if ent:
                ent["last_verified"] = _now_iso()
                self._dirty = True

    def record_aggregated_mention(
        self,
        slug: str,
        *,
        context_type: str,
        source_key: str,
        snippet: str = "",
        matched_text: str = "",
        when: str | None = None,
        count: int = 1,
        recent_cap: int = 5,
    ) -> bool:
        """Record a narrative mention as a per-entity AGGREGATE instead of a triple.

        Structural fix for the chat-mention litter class (2026-06-11): the
        per-conversation ``(chat:<conv_id>, references, entity)`` triples
        created one document node per conversation and one edge per
        (conversation, entity) pair — unbounded growth over years of chat.
        High-volume / low-signal-density contexts (``chat`` by default, see
        ``aggregate_contexts`` in ``_meta/mention-scan/config/scan.yaml``)
        now strengthen the ENTITY itself:

        ``entity["aggregated_mentions"][context_type] = {``
        ``    "count": <total mention events, monotonic>,``
        ``    "last_seen": <ISO of most recent mention>,``
        ``    "recent": [  # bounded at recent_cap, most-recent-first``
        ``        {"source": <raw source key, e.g. "chat:<conv_id>">,``
        ``         "count": <events from this source>,``
        ``         "last_seen": ..., "snippet": ..., "matched_text": ...},``
        ``    ],``
        ``}``

        ``count`` is the TRUE total of mention events (never trimmed);
        ``recent`` is an explicitly-bounded most-recently-active source
        list (Rule 20: the capped list is labeled as recent, the count is
        honest). Same ``source_key`` updates its entry in place and moves
        it to the front — re-mentions never grow the list.

        Also bumps ``last_encountered`` (NOT ``last_accessed`` — re-mention
        is corroboration, not a query; bumping access would defeat
        unaccessed decay, mirroring ``_merge_existing`` semantics).

        Returns True iff the slug exists and the aggregate was updated.
        Never raises.
        """
        if not slug or not source_key:
            return False
        try:
            count = max(1, int(count))
        except Exception:
            count = 1
        when_iso = when or _now_iso()
        with self._lock:
            ent = self._entities.get(slug)
            if not ent:
                return False
            agg = ent.get("aggregated_mentions")
            if not isinstance(agg, dict):
                agg = {}
                ent["aggregated_mentions"] = agg
            rec = agg.get(context_type)
            if not isinstance(rec, dict):
                rec = {"count": 0, "last_seen": "", "recent": []}
                agg[context_type] = rec
            rec["count"] = int(rec.get("count", 0) or 0) + count
            # last_seen is monotonic-by-arrival; folding old data (migration)
            # passes historical timestamps, so keep the max lexicographically
            # (ISO-8601 sorts correctly).
            prior_seen = str(rec.get("last_seen") or "")
            rec["last_seen"] = max(prior_seen, when_iso)
            recent = rec.get("recent")
            if not isinstance(recent, list):
                recent = []
            entry = None
            for existing in recent:
                if isinstance(existing, dict) and existing.get("source") == source_key:
                    entry = existing
                    break
            if entry is not None:
                recent.remove(entry)
                entry["count"] = int(entry.get("count", 0) or 0) + count
                entry["last_seen"] = max(str(entry.get("last_seen") or ""), when_iso)
                if snippet:
                    entry["snippet"] = snippet
                if matched_text:
                    entry["matched_text"] = matched_text
            else:
                entry = {
                    "source": source_key,
                    "count": count,
                    "last_seen": when_iso,
                    "snippet": snippet,
                    "matched_text": matched_text,
                }
            recent.insert(0, entry)
            if recent_cap > 0:
                del recent[recent_cap:]
            rec["recent"] = recent
            ent["last_encountered"] = when_iso
            self._dirty = True
            return True

    def get_aggregated_mentions(self, slug: str) -> dict:
        """Return a defensive copy of the entity's aggregated-mention map.

        Shape: ``{context_type: {count, last_seen, recent: [...]}}``.
        Empty dict for unknown slugs or entities without aggregates.
        """
        with self._lock:
            ent = self._entities.get(slug)
            if not ent:
                return {}
            agg = ent.get("aggregated_mentions")
            if not isinstance(agg, dict):
                return {}
            out: dict = {}
            for ctx, rec in agg.items():
                if not isinstance(rec, dict):
                    continue
                out[ctx] = {
                    "count": int(rec.get("count", 0) or 0),
                    "last_seen": str(rec.get("last_seen") or ""),
                    "recent": [dict(r) for r in rec.get("recent", []) if isinstance(r, dict)],
                }
            return out

    def add_alias(self, slug: str, alias: str) -> bool:
        """Add an alias to an existing entity."""
        with self._lock:
            ent = self._entities.get(slug)
            if not ent:
                return False
            aliases = set(ent.get("aliases", []))
            if alias not in aliases:
                aliases.add(alias)
                ent["aliases"] = sorted(aliases)
                self._index_alias(alias, slug)
                self._dirty = True
                self._bump_proposal_version()
            return True

    def seed_user_aliases(
        self, owner_slug: str, labels: list[str]
    ) -> list[str]:
        """Route generic third-person owner labels to the canonical owner slug.

        LLM extraction across ingest / compile / chat / dream pipelines
        routinely emits a generic entity literally named "user" / "the user"
        for the vault owner (e.g. a source's author field, "the user prefers
        X"). Because :meth:`add` consults :meth:`resolve` first, aliasing
        those labels to the owner's slug makes every such fact attach to the
        canonical owner entity instead of spawning a placeholder ``user``
        hub that duplicates the owner.

        Only GENERIC third-person labels belong here. NEVER pass the pronouns
        "I" / "me" — in chat prose they are ambiguous between the owner and
        the agent, and aliasing them would mis-route agent self-references.

        Idempotent. Skips any label that slugifies to ``owner_slug`` (so the
        owner's own name can't be aliased to itself) and any label already
        held by a DIFFERENT existing entity slug (Tier-1 exact-slug match in
        ``resolve`` would shadow the alias anyway — the boot routine merges
        such a ghost into the owner first). Returns the labels added/refreshed.
        """
        if owner_slug not in self._entities:
            return []
        added: list[str] = []
        for raw in labels:
            label = _sanitize_name(raw or "")
            if not label:
                continue
            lbl_slug = _slugify(label)
            if not lbl_slug or lbl_slug == owner_slug:
                continue
            # A label that is itself a distinct live entity slug would be
            # shadowed by resolve()'s Tier-1 exact-slug match — don't claim
            # to have aliased it. The boot routine merges such ghosts first.
            if lbl_slug in self._entities:
                continue
            if self.add_alias(owner_slug, label):
                added.append(label)
        return added

    def restore(self, slug: str, entity_data: dict) -> bool:
        """Resurrect an entity at the given slug from a snapshot.

        Used by ``KnowledgeGraph.unmerge_entities`` to reverse a destructive
        merge. ``entity_data`` is typically the full dict captured from
        ``self.get(slug_remove)`` BEFORE ``merge()`` destroyed the row, so
        restoration is lossless on every field (canonical_name, aliases,
        authority, first_seen, access_count, status, decay_condition,
        last_verified, etc.).

        Returns True on success. Returns False (idempotent no-op) when
        the slug is already occupied by an entity with the same
        canonical_name — the caller can treat this as already-restored.
        Returns False when the slug is occupied by a DIFFERENT entity
        — the caller surfaces that conflict.
        """
        with self._lock:
            existing = self._entities.get(slug)
            canonical = (entity_data or {}).get("canonical_name", "")
            if not canonical:
                return False
            if existing:
                # Idempotent restore: same canonical name = treat as success
                return existing.get("canonical_name") == canonical

            ent = dict(entity_data)
            # Default any missing fields so the row is well-formed even when
            # the snapshot came from an older schema (forward compatibility).
            ent.setdefault("aliases", [])
            ent.setdefault("authority", "system")
            ent.setdefault("status", "active")
            ent.setdefault("first_seen", _now_iso())
            ent.setdefault("last_accessed", _now_iso())
            ent.setdefault("access_count", 0)

            self._entities[slug] = ent

            # Re-establish index entries
            self._name_index[canonical.lower()] = slug
            for alias in ent.get("aliases", []) or []:
                if isinstance(alias, str) and alias:
                    self._index_alias(alias, slug)

            self._dirty = True
            self._bump_proposal_version()
            self.invalidate_embedding_cache(slug)
            log.info("Entity restored at slug='%s' (canonical='%s')", slug, canonical)
            return True

    def merge(self, slug_keep: str, slug_remove: str) -> bool:
        """Merge two entities. Keeps slug_keep, removes slug_remove.

        Aliases from removed entity are added to kept entity.
        Returns True if merge happened.
        """
        with self._lock:
            keep = self._entities.get(slug_keep)
            remove = self._entities.get(slug_remove)
            if not keep or not remove:
                return False

            # Merge aliases (include the removed entity's canonical name)
            keep_aliases = set(keep.get("aliases", []))
            keep_aliases.add(remove["canonical_name"])
            keep_aliases.update(remove.get("aliases", []))
            keep["aliases"] = sorted(keep_aliases)

            # Upgrade authority
            auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
            if auth_rank.get(remove.get("authority", "inferred"), 0) > auth_rank.get(keep.get("authority", "inferred"), 0):
                keep["authority"] = remove["authority"]

            # Keep earliest first_seen
            if remove.get("first_seen", "z") < keep.get("first_seen", "z"):
                keep["first_seen"] = remove["first_seen"]

            # Sum access counts
            keep["access_count"] = keep.get("access_count", 0) + remove.get("access_count", 0)

            # Remove the merged entity
            del self._entities[slug_remove]

            # Rebuild indexes
            self._rebuild_indexes()
            self._dirty = True
            self._bump_proposal_version()

            log.info("Merged entity '%s' into '%s'", slug_remove, slug_keep)
            return True

    def get_slug_redirect(self, old_slug: str) -> str | None:
        """Check if a slug was merged into another entity.

        After merge, the old slug's canonical name becomes an alias of the kept entity.
        This allows callers to find the new slug for a merged entity.
        """
        with self._lock:
            # Check alias index — merged entity's name is stored as alias
            for alias_lower, slug in self._alias_index.items():
                if _slugify(alias_lower) == old_slug:
                    return slug
            return None

    def upgrade_authority(self, slug: str, new_authority: str) -> bool:
        """Upgrade authority for an entity (never downgrades)."""
        with self._lock:
            ent = self._entities.get(slug)
            if not ent:
                return False
            auth_rank = {"inferred": 0, "system": 1, "explicit": 2}
            if auth_rank.get(new_authority, 0) > auth_rank.get(ent.get("authority", "inferred"), 0):
                ent["authority"] = new_authority
                self._dirty = True
                # Authority picks the keeper in the cosine rule — a scan input.
                self._bump_proposal_version()
                return True
            return False

    # ── Decay ──

    def mark_decayed(self, slug: str) -> None:
        """Mark an entity as decayed."""
        with self._lock:
            ent = self._entities.get(slug)
            if ent and ent.get("status") != "decayed":
                ent["status"] = "decayed"
                ent["decayed_at"] = _now_iso()
                self._dirty = True
                self._bump_proposal_version()

    # ── Search ──

    def set_infrastructure_blocklist(self, names: frozenset[str] | set[str]) -> None:
        """Install the infrastructure-name blocklist (lowercase exact-match).
        Names in this set are rejected by ``add()`` — see __init__ notes."""
        self._infra_blocklist = frozenset(n.strip().lower() for n in names if n and n.strip())

    def set_junk_checker(self, checker: Callable[[str], bool] | None) -> None:
        """Install the structural junk-name classifier (2026-07-06 audit).

        ``checker(name) -> True`` means the name is structurally invalid (a
        date, amount, pronoun, template placeholder, stringified collection,
        sentence fragment, …) and ``add()`` must refuse it. Injected by
        KnowledgeGraph so the same gate ``add_triple`` uses protects every
        DIRECT ``registry.add`` caller too — see __init__ notes."""
        self._junk_checker = checker

    def remove_entity(self, slug: str) -> bool:
        """Hard-remove an entity from the registry (prune path — infra names,
        never user knowledge). Returns True when something was removed."""
        with self._lock:
            if slug not in self._entities:
                return False
            del self._entities[slug]
            self._rebuild_indexes()
            self._dirty = True
            self._bump_proposal_version()
            return True

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """Search entities by name/alias. Returns list of matches."""
        query_lower = query.lower()
        results = []

        with self._lock:
            for slug, ent in self._entities.items():
                if ent.get("status") == "decayed":
                    continue
                name = ent["canonical_name"]
                match = query_lower in name.lower()
                if not match:
                    match = any(query_lower in a.lower() for a in ent.get("aliases", []))
                if match:
                    results.append({
                        "slug": slug,
                        "name": name,
                        "entity_type": ent.get("entity_type", "thing"),
                        "authority": ent.get("authority", "inferred"),
                        "aliases": ent.get("aliases", []),
                        "access_count": ent.get("access_count", 0),
                    })

        _auth_rank = {"explicit": 2, "system": 1, "inferred": 0}
        results.sort(key=lambda x: (
            _auth_rank.get(x.get("authority", "inferred"), 0),
            x.get("access_count", 0),
        ), reverse=True)
        return results[:limit]

    def list_all(self, include_decayed: bool = False) -> list[dict]:
        """List all entities.

        By default excludes both ``decayed`` AND ``retracted`` entities — a
        retracted entity is one the cleanup sweep (or a user) has decided is
        NOT knowledge, so it must not resurface as a graph node / etype / query
        result (2026-07-06 epistemic audit: previously only ``decayed`` was
        filtered, so ``sweep_junk``-retracted junk kept shipping to the graph
        UI as zero-connection nodes). ``include_decayed=True`` returns
        everything for admin / debug / migration callers.
        """
        results = []
        with self._lock:
            for slug, ent in self._entities.items():
                if not include_decayed and ent.get("status") in ("decayed", "retracted"):
                    continue
                results.append({"slug": slug, **ent})
        return results

    # ── Stats ──

    def stats(self) -> dict:
        """Entity statistics."""
        with self._lock:
            active = [e for e in self._entities.values() if e.get("status", "active") == "active"]
            decayed = [e for e in self._entities.values() if e.get("status") == "decayed"]
            total = len(self._entities)

        type_counts: dict[str, int] = {}
        for ent in active:
            etype = ent.get("entity_type", "thing")
            type_counts[etype] = type_counts.get(etype, 0) + 1

        authority_counts: dict[str, int] = {}
        for ent in active:
            auth = ent.get("authority", "inferred")
            authority_counts[auth] = authority_counts.get(auth, 0) + 1

        return {
            "total": total,
            "active": len(active),
            "decayed": len(decayed),
            "by_type": type_counts,
            "by_authority": authority_counts,
        }

    def export_snapshot_reader(self) -> RegistrySnapshotReader:
        """Return a :class:`RegistrySnapshotReader` built from the current
        in-memory indexes.

        Sprint γ.3 Phase 2 (2026-05-15). Avoids a disk round-trip when
        the main process wants to hand a worker an immutable snapshot
        directly (e.g. via :mod:`multiprocessing`'s shared-state
        primitives or pickle-over-pipe). The reader holds defensive
        copies of the indexes, so subsequent mutations on this registry
        do not affect the reader.

        Returns a valid reader even when the registry is empty (0
        entities, 0 names, 0 aliases) — workers can construct a noop
        resolver from a fresh boot.
        """
        with self._lock:
            entity_count = len(self._entities)
            name_index = dict(self._name_index)
            alias_index = dict(self._alias_index)
        return RegistrySnapshotReader(
            name_index=name_index,
            alias_index=alias_index,
            entity_count=entity_count,
            schema_version=_ENTITY_INDEXES_SCHEMA_VERSION,
            saved_at=_now_iso(),
        )

    @property
    def entities(self) -> dict[str, dict[str, Any]]:
        """Snapshot view of entity data (for graph building).

        Returns a SHALLOW COPY of the outer dict so callers (graph.build,
        KBService, query_entity, etc.) can iterate .items() safely even
        while other threads are adding/merging entities. Inner per-entity
        dicts remain shared references — existing read-only access patterns
        (``registry.entities[slug].get("entity_type")``) still work; callers
        that mutate would need to go through registry methods anyway.
        """
        with self._lock:
            return dict(self._entities)

    @property
    def dirty(self) -> bool:
        with self._lock:
            return self._dirty

    @dirty.setter
    def dirty(self, value: bool) -> None:
        with self._lock:
            self._dirty = value
