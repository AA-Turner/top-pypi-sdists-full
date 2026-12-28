"""CollectionsService — Phase 1 user-defined databases with typed properties.

A collection is a user-defined database (Notion-style): a named schema of
typed properties + items stored as markdown files whose frontmatter carries
the property values. The UI renders collections through the shared
DatabaseViews components (list / kanban / gallery / calendar).

Storage layout (vault root):
    agntspace-collections/
    └── <collection-slug>/
        ├── schema.yaml          ← name + description + typed property defs
        └── items/
            └── <item-slug>.md   ← frontmatter: slug/title/timestamps +
                                    ``properties:`` mapping; body = free notes

Architectural invariants:
    1. Property values are validated STRICTLY on write against the schema
       (``schemas.validate_item_values``) and passed through PERMISSIVELY on
       read — a schema edit never makes existing items unreadable. Values
       for since-removed properties stay harmlessly in frontmatter.
    2. All writes go through ``VaultWriter`` with
       ``trust_reason="collections_edit"`` (the routes are user-initiated /
       contract-middleware-exempt, so the runtime guard needs the trust
       label — same pattern as career_facts_edit, session 2026-05-19).
    3. Slugs are validated at every boundary (path-injection guard).
       Collection slugs are unique (collision → FileExistsError → 409);
       item slugs get a numeric suffix on collision (titles may repeat).
    4. Fail-soft activity emission; a broken logger never breaks a save.
    5. Error contract for the route layer:
         KeyError        → 404 (unknown collection / item / bad slug shape)
         ValueError      → 400 (validation failure)
         FileExistsError → 409 (collection slug collision)

Phase 2 (deferred, documented): relation/rollup/formula property types,
agent tools + skill, CSV import, per-view saved filters/sorts, CLI commands.
"""
from __future__ import annotations

import logging
import os
import re
import shutil
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import frontmatter
import yaml

from agntspace.collections.schemas import (
    COMPUTED_TYPES,
    cross_reference_errors,
    derive_slug,
    normalize_properties,
    normalize_property_def,
    validate_item_values,
)
from agntspace.vault.path_limits import file_state, name_room, new_file_error, trim_slug
from agntspace.vault.paths import VaultPaths
from agntspace.vault.writer import VaultWriter

log = logging.getLogger(__name__)

__all__ = ["CollectionsService"]

_COLLECTIONS_DIR = "collections"  # logical prefix; VaultPaths resolves to agntspace-collections/
_TRUST_REASON = "collections_edit"

# Same canonical slug shape the career subsystem enforces: ASCII lowercase
# alphanumerics + single hyphens, no leading/trailing hyphen.
_CANONICAL_SLUG_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

_ITEM_LIST_HARD_CAP = 500  # arch:deterministic — runaway guard on a single page fetch

# An item's slug is its file name. 120 characters keep the file inside every
# path limit for a vault in an ordinary folder, and are the same on every
# computer, so one title gives one slug wherever the import runs. Where the
# folder's own path leaves less room, the slug is cut further, down to a
# floor below which a name would stop saying what the item is.
_ITEM_SLUG_MAX = 120  # arch:deterministic — file-name budget, a filesystem limit
_ITEM_SLUG_MIN = 16  # arch:deterministic — shortest slug that still names the item
_ITEM_SLUG_SUFFIX_ROOM = 6  # arch:deterministic — room for the "-N" added when a title repeats


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _validate_slug(slug: object, *, kind: str) -> str:
    """Boundary guard — closes the path-injection class.

    Raises ``KeyError`` (route layer maps to 404) so a hostile
    ``../../etc/passwd`` probe is indistinguishable from a missing record.
    """
    if not isinstance(slug, str) or not slug.strip():
        raise KeyError(f"{kind} slug must be a non-empty string")
    candidate = slug.strip()
    if not _CANONICAL_SLUG_RE.match(candidate):
        raise KeyError(
            f"{kind} slug {candidate[:80]!r} is not canonical "
            f"(lowercase alphanumerics + hyphens only)"
        )
    return candidate


class CollectionsService:
    """CRUD over user-defined collections + their typed items."""

    def __init__(
        self,
        vault_paths: VaultPaths,
        vault_writer: VaultWriter,
        activity_logger: Any | None = None,
        index: Any | None = None,
    ) -> None:
        self._paths = vault_paths
        self._writer = vault_writer
        self._activity = activity_logger
        # Collections Phase 2 (2026-06-11) — optional CollectionsIndex over
        # collections.db. DERIVED state: markdown files stay the source of
        # truth; the index makes list reads O(changed files) via per-list
        # mtime reconcile and gives future filters/sorts/relations a
        # queryable substrate. None (tests / minimal installs / failed
        # boot wiring) → every read takes the legacy file walk, writes
        # skip the write-through. ANY index failure degrades the same way:
        # reads fall back, writes log at warning (the file is already on
        # disk = truth; the next list's reconcile re-parses it).
        self._index = index

    # ── internals ──────────────────────────────────────────────────

    def _collections_root(self):
        return self._paths.resolve(_COLLECTIONS_DIR)

    def _collection_dir(self, slug: str):
        return self._collections_root() / slug

    def _schema_path_logical(self, slug: str) -> str:
        return f"{_COLLECTIONS_DIR}/{slug}/schema.yaml"

    def _item_path_logical(self, slug: str, item_slug: str) -> str:
        return f"{_COLLECTIONS_DIR}/{slug}/items/{item_slug}.md"

    def _private(self, slug: str, item: str | None = None, *, tree: bool = False) -> bool:
        contract = getattr(self._writer, "_privacy_contract", None)
        if contract is None:
            return False
        path = (self._item_path_logical(slug, item) if item else
                f"{_COLLECTIONS_DIR}/{slug}" if tree else self._schema_path_logical(slug))
        return contract.is_strictly_private(path, tree=tree) is True

    def _read_schema(self, slug: str) -> dict[str, Any]:
        """Load + minimally repair a collection's schema.yaml.

        Raises KeyError when the collection doesn't exist. Malformed YAML
        raises ValueError with an actionable message (the file is
        user-editable on disk; we refuse to guess).
        """
        schema_file = self._collection_dir(slug) / "schema.yaml"
        if self._private(slug) or not schema_file.is_file():
            raise KeyError(f"unknown collection {slug!r}")
        try:
            raw = yaml.safe_load(schema_file.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ValueError(
                f"collection {slug!r} has malformed schema.yaml — fix it on "
                f"disk at agntspace-collections/{slug}/schema.yaml ({exc})"
            ) from exc
        if not isinstance(raw, dict):
            raise ValueError(f"collection {slug!r} schema.yaml is not a mapping")
        # Read-side permissiveness: tolerate missing fields; properties that
        # fail normalization are dropped with a warning rather than bricking
        # the collection (the user may have hand-edited the YAML).
        props_raw = raw.get("properties")
        properties: list[dict[str, Any]] = []
        seen_keys: set[str] = set()
        if isinstance(props_raw, list):
            for p in props_raw:
                try:
                    # Per-property normalization ONLY — the cross-property
                    # pass runs below over the survivor list, because a
                    # rollup/formula validated in isolation can never see
                    # its sibling relation and would always drop here.
                    prop = normalize_property_def(p)
                except ValueError as exc:
                    log.warning("collection %s: dropping malformed property: %s", slug, exc)
                    continue
                if prop["key"] in seen_keys:
                    log.warning(
                        "collection %s: dropping duplicate property key %r",
                        slug, prop["key"],
                    )
                    continue
                seen_keys.add(prop["key"])
                properties.append(prop)
        # Cross-property pass, permissively: a computed property whose
        # sibling reference no longer holds (hand-edited YAML, a relation
        # renamed on disk) drops with a warning — never the collection.
        # normalize_properties above validates each property in ISOLATION
        # precisely so one bad property can be dropped; the cross check
        # therefore has to run here over the assembled survivor list.
        cross_errors = cross_reference_errors(properties)
        if cross_errors:
            dropped_keys = set()
            for key, msg in cross_errors:
                dropped_keys.add(key)
                log.warning("collection %s: dropping computed property: %s", slug, msg)
            properties = [p for p in properties if p["key"] not in dropped_keys]
        return {
            "slug": slug,
            "name": str(raw.get("name") or slug),
            "description": str(raw.get("description") or ""),
            "created_at": str(raw.get("created_at") or ""),
            "updated_at": str(raw.get("updated_at") or ""),
            "properties": properties,
        }

    def _write_schema(self, schema: dict[str, Any]) -> None:
        content = yaml.safe_dump(
            {
                "name": schema["name"],
                "slug": schema["slug"],
                "description": schema["description"],
                "created_at": schema["created_at"],
                "updated_at": schema["updated_at"],
                "properties": schema["properties"],
            },
            sort_keys=False,
            allow_unicode=True,
        )
        self._writer.write(
            self._schema_path_logical(schema["slug"]),
            content,
            versioned=False,
            trust_reason=_TRUST_REASON,
        )

    def _count_items(self, slug: str) -> int:
        items_dir = self._collection_dir(slug) / "items"
        if not items_dir.is_dir():
            return 0
        return sum(1 for p in items_dir.glob("*.md") if p.is_file() and not self._private(slug, p.stem))

    def _emit(self, action: str, summary: str, *, importance: str = "low",
              details: dict[str, Any] | None = None) -> None:
        """Fail-soft activity emission (Rule 13 — agent sees user actions)."""
        logger = self._activity
        if logger is None:
            return
        try:
            log_fn = getattr(logger, "log", None)
            if log_fn is None:
                return
            log_fn(category="user", action=action, summary=summary,
                   importance=importance, details=details or {})
        except Exception as exc:  # noqa: BLE001
            log.debug("activity logger raised on %s: %s", action, exc)

    # ── index plumbing (Collections Phase 2, 2026-06-11) ───────────

    @staticmethod
    def _stat_mtime_ns(path) -> int:  # noqa: ANN001
        """File mtime in ns; 0 on any failure (forces re-parse next list)."""
        try:
            return int(path.stat().st_mtime_ns)
        except OSError:
            return 0

    def _item_file(self, collection_slug: str, item_slug: str):
        return self._collection_dir(collection_slug) / "items" / f"{item_slug}.md"

    def _index_upsert_failsoft(self, collection_slug: str, item: dict[str, Any]) -> None:
        """Write-through after a successful file write. NEVER raises —
        the file is already on disk (= truth); a missed upsert merely means
        the next list's mtime reconcile re-parses that one file."""
        if self._index is None:
            return
        try:
            mtime_ns = self._stat_mtime_ns(self._item_file(collection_slug, item["slug"]))
            self._index.upsert_item(collection_slug, item, mtime_ns=mtime_ns)
        except Exception as exc:  # noqa: BLE001
            log.warning("collections index upsert failed for %s/%s: %s",
                        collection_slug, item.get("slug"), exc)

    def _index_delete_failsoft(self, collection_slug: str, item_slug: str) -> None:
        if self._index is None:
            return
        try:
            self._index.delete_item(collection_slug, item_slug)
        except Exception as exc:  # noqa: BLE001
            log.warning("collections index delete failed for %s/%s: %s",
                        collection_slug, item_slug, exc)

    def _index_drop_collection_failsoft(self, collection_slug: str) -> None:
        if self._index is None:
            return
        try:
            self._index.delete_collection(collection_slug)
        except Exception as exc:  # noqa: BLE001
            log.warning("collections index drop failed for %s: %s",
                        collection_slug, exc)

    def _reconcile_index(self, collection_slug: str, items_dir) -> None:  # noqa: ANN001
        """Bring the index in line with the on-disk truth for ONE collection.

        One ``os.scandir`` pass collects ``{slug: mtime_ns}`` for every
        ``*.md`` item file; diffed against the indexed baseline:
        new/changed files re-parse + upsert, vanished slugs drop. This is
        the freshness contract that makes index-served reads safe against
        out-of-band edits (Obsidian, scripts) — hand-edits win within one
        read, never a stale-cache window (the structural answer to the
        stacked-TTL / silent-staleness lesson class).

        A corrupt item is removed from the index and skipped — parity with
        the legacy walk's "one corrupt item never blanks the list". Raises
        on index errors; the caller falls back to the legacy walk.
        """
        on_disk: dict[str, int] = {}
        try:
            with os.scandir(items_dir) as entries:
                for entry in entries:
                    if not entry.name.endswith(".md") or not entry.is_file():
                        continue
                    try:
                        mtime_ns = int(entry.stat().st_mtime_ns)
                    except OSError:
                        mtime_ns = 0
                    on_disk[entry.name[:-3]] = mtime_ns
        except FileNotFoundError:
            pass  # no items/ dir yet — index reconciles to empty below

        indexed = self._index.indexed_mtimes(collection_slug)

        stale_or_new = [
            slug for slug, mtime in on_disk.items()
            if indexed.get(slug) != mtime or mtime == 0
        ]
        vanished = [slug for slug in indexed if slug not in on_disk]

        for slug in stale_or_new:
            try:
                item = self._read_item(collection_slug, slug)
            except Exception as exc:  # noqa: BLE001 — corrupt file: drop from index, keep going
                log.warning("skipping unreadable item %s/%s during reconcile: %s",
                            collection_slug, slug, exc)
                self._index.delete_item(collection_slug, slug)
                continue
            self._index.upsert_item(
                collection_slug, item, mtime_ns=on_disk.get(slug, 0),
            )
        if vanished:
            self._index.delete_items(collection_slug, vanished)

    # ── collection CRUD ────────────────────────────────────────────

    def list_collections(self) -> dict[str, Any]:
        """All collections, newest-first. Rule 20 shape.

        Bounded by domain in practice (a user has tens of collections, not
        thousands) — the list is exhaustive, ``total`` is the true count.
        """
        root = self._collections_root()
        items: list[dict[str, Any]] = []
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if not child.is_dir() or child.name.startswith("."):
                    continue
                if self._private(child.name) or not (child / "schema.yaml").is_file():
                    continue  # not a collection (defensive against stray dirs)
                try:
                    schema = self._read_schema(child.name)
                except (KeyError, ValueError) as exc:
                    log.warning("skipping unreadable collection %s: %s", child.name, exc)
                    continue
                schema["item_count"] = self._count_items(child.name)
                items.append(schema)
        items.sort(key=lambda c: c.get("created_at") or "", reverse=True)
        return {"items": items, "total": len(items), "has_more": False}

    def create_collection(
        self,
        name: str,
        *,
        description: str = "",
        properties: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Create a collection. Slug derived from name; collision → 409."""
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("collection name must be non-empty")
        slug = derive_slug(clean_name)
        if not slug:
            raise ValueError(
                f"collection name {clean_name!r} produces an empty slug — "
                f"use at least one alphanumeric character"
            )
        if (self._collection_dir(slug) / "schema.yaml").is_file():
            raise FileExistsError(
                f"a collection with slug {slug!r} already exists — pick a "
                f"different name"
            )
        normalized_props = normalize_properties(properties)
        self._validate_schema_references(slug, normalized_props)
        now = _now_iso()
        schema = {
            "slug": slug,
            "name": clean_name,
            "description": str(description or "").strip(),
            "created_at": now,
            "updated_at": now,
            "properties": normalized_props,
        }
        self._write_schema(schema)
        # Pre-create items/ so the folder is discoverable on disk from day one
        # (Rule 18 drop-zone spirit, scoped to the collection).
        (self._collection_dir(slug) / "items").mkdir(parents=True, exist_ok=True)
        self._emit(
            "collection_created",
            f"Created collection '{clean_name}' with {len(normalized_props)} properties",
            importance="medium",
            details={"slug": slug, "properties": [p["key"] for p in normalized_props]},
        )
        schema["item_count"] = 0
        return schema

    def get_collection(self, slug: str) -> dict[str, Any]:
        slug = _validate_slug(slug, kind="collection")
        schema = self._read_schema(slug)
        schema["item_count"] = self._count_items(slug)
        return schema

    def update_collection(
        self,
        slug: str,
        *,
        name: str | None = None,
        description: str | None = None,
        properties: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Patch a collection's name / description / property schema.

        ``properties`` replaces the schema wholesale (validated). Removing a
        property leaves its values harmlessly orphaned in item frontmatter;
        re-adding the key later makes them visible again. Type changes are
        allowed — reads are permissive, the next WRITE to an item validates
        against the new type.
        """
        slug = _validate_slug(slug, kind="collection")
        schema = self._read_schema(slug)
        changed: list[str] = []
        if name is not None:
            clean = str(name).strip()
            if not clean:
                raise ValueError("collection name must be non-empty")
            if clean != schema["name"]:
                schema["name"] = clean
                changed.append("name")
        if description is not None and str(description).strip() != schema["description"]:
            schema["description"] = str(description).strip()
            changed.append("description")
        if properties is not None:
            new_props = normalize_properties(properties)
            self._validate_schema_references(slug, new_props)
            schema["properties"] = new_props
            changed.append("properties")
        if changed:
            schema["updated_at"] = _now_iso()
            self._write_schema(schema)
            self._emit(
                "collection_updated",
                f"Updated collection '{schema['name']}' ({', '.join(changed)})",
                details={"slug": slug, "changed": changed},
            )
        schema["item_count"] = self._count_items(slug)
        return schema

    def delete_collection(self, slug: str) -> dict[str, Any]:
        """Delete a collection + every item in it. Idempotent.

        Rule 18 phantom-cleanup shape: missing collection returns
        ``{deleted: False, reason: "not_found"}`` — safe to retry, never 500.
        """
        slug = _validate_slug(slug, kind="collection")
        coll_dir = self._collection_dir(slug)
        if self._private(slug, tree=True) or not (coll_dir / "schema.yaml").is_file():
            return {"deleted": False, "slug": slug, "reason": "not_found"}
        item_count = self._count_items(slug)
        shutil.rmtree(coll_dir, ignore_errors=False)
        self._index_drop_collection_failsoft(slug)
        self._emit(
            "collection_deleted",
            f"Deleted collection '{slug}' ({item_count} items)",
            importance="medium",
            details={"slug": slug, "item_count": item_count},
        )
        return {"deleted": True, "slug": slug, "item_count": item_count}

    # ── relation / computed properties (2026-08-27) ────────────────

    def _validate_schema_references(
        self, slug: str, properties: list[dict[str, Any]],
    ) -> None:
        """Cross-COLLECTION checks the pure layer cannot do (I/O).

        A relation's target collection must exist (self-relations are
        legal — ``target == slug`` is fine even during create, when the
        schema file isn't on disk yet). A rollup's target_key must exist
        on the target collection so a typo fails the schema write, not
        surface as a forever-None column.
        """
        by_key = {p["key"]: p for p in properties}
        for prop in properties:
            if prop["type"] == "relation":
                target = prop["target"]
                if target == slug:
                    continue  # self-relation
                if not (self._collection_dir(target) / "schema.yaml").is_file():
                    raise ValueError(
                        f"relation {prop['key']!r}: target collection "
                        f"{target!r} does not exist"
                    )
            elif prop["type"] == "rollup" and prop["aggregation"] != "count":
                relation = by_key[prop["relation_key"]]  # pure layer guaranteed
                target = relation["target"]
                target_props = (
                    by_key
                    if target == slug
                    else {p["key"]: p for p in self._read_schema(target)["properties"]}
                )
                referee = target_props.get(prop["target_key"])
                if referee is None:
                    raise ValueError(
                        f"rollup {prop['key']!r}: target collection "
                        f"{target!r} has no property {prop['target_key']!r}"
                    )
                if referee["type"] in COMPUTED_TYPES:
                    raise ValueError(
                        f"rollup {prop['key']!r}: target property "
                        f"{prop['target_key']!r} is computed — rollups "
                        f"aggregate stored values only"
                    )

    def _validate_relation_values(
        self, schema: dict[str, Any], values: dict[str, Any],
    ) -> None:
        """Write-time referential check: every relation slug must resolve
        to a real item in the target collection (strict on write; a target
        item deleted LATER leaves a dangling ref that reads permissively)."""
        for prop in schema["properties"]:
            if prop["type"] != "relation" or prop["key"] not in values:
                continue
            items_dir = self._collection_dir(prop["target"]) / "items"
            for ref in values[prop["key"]] or []:
                if not _CANONICAL_SLUG_RE.match(ref) or not (items_dir / f"{ref}.md").is_file():
                    raise ValueError(
                        f"property {prop['key']!r}: no item {ref!r} in "
                        f"collection {prop['target']!r}"
                    )

    def _target_values_map(self, target_slug: str) -> dict[str, dict[str, Any]]:
        """slug → stored values for EVERY item of a target collection
        (rollups aggregate over the real full set, never a capped page —
        Rule 20). Served from the SQLite index when wired (reconciled
        first, so hand-edits still win) — a 5k-item target would otherwise
        re-parse 5k files per read call; the file walk stays as the exact
        fallback."""
        items_dir = self._collection_dir(target_slug) / "items"
        if self._index is not None and not self._private(target_slug, tree=True):
            try:
                self._reconcile_index(target_slug, items_dir)
                out: dict[str, dict[str, Any]] = {}
                offset = 0
                while True:
                    rows = self._index.page(target_slug, limit=500, offset=offset)
                    if not rows:
                        break
                    for row in rows:
                        values = row.get("values")
                        out[row["slug"]] = dict(values) if isinstance(values, dict) else {}
                    if len(rows) < 500:
                        break
                    offset += len(rows)
                return out
            except Exception as exc:  # noqa: BLE001 — broken index never breaks a rollup
                log.warning(
                    "rollup index read failed for %s — falling back to file walk: %s",
                    target_slug, exc,
                )
        out = {}
        if not items_dir.is_dir() or self._private(target_slug):
            return out
        for path in items_dir.glob("*.md"):
            if self._private(target_slug, path.stem):
                continue
            try:
                post = frontmatter.load(str(path))
                props = (post.metadata or {}).get("properties")
                out[path.stem] = dict(props) if isinstance(props, dict) else {}
            except Exception as exc:  # noqa: BLE001 — one corrupt item never breaks a rollup
                log.warning("rollup skipping unreadable target item %s: %s", path, exc)
        return out

    @staticmethod
    def _aggregate(aggregation: str, numbers: list[float], resolved: int):
        if aggregation == "count":
            return resolved
        if not numbers:
            return None
        if aggregation == "sum":
            return sum(numbers)
        if aggregation == "avg":
            return sum(numbers) / len(numbers)
        if aggregation == "min":
            return min(numbers)
        return max(numbers)

    def _enrich_computed(
        self, slug: str, schema: dict[str, Any], items: list[dict[str, Any]],
    ) -> None:
        """Fill rollup + formula values into each item's ``values`` —
        READ path only; the write path rejects these keys, and computed
        values overwrite anything a hand-edited file carries (the
        computation is the truth). Rollups first, then formulas (which
        may reference rollup keys — the schema layer forbids
        formula-on-formula, so this order is a full evaluation)."""
        props = schema.get("properties") or []
        # Do this only on returned items. Never persist a redacted relationship.
        for rel in props:
            if rel["type"] != "relation" or not self._private(rel["target"], tree=True):
                continue
            for item in items:
                values = item.get("values") or {}
                refs = values.get(rel["key"])
                if refs:
                    visible = [r for r in (refs if isinstance(refs, list) else [refs])
                               if isinstance(r, str) and not self._private(rel["target"], r)]
                    values[rel["key"]] = visible if isinstance(refs, list) else next(iter(visible), None)
        rollups = [p for p in props if p["type"] == "rollup"]
        formulas = [p for p in props if p["type"] == "formula"]
        if not rollups and not formulas:
            return

        by_key = {p["key"]: p for p in props}
        target_maps: dict[str, dict[str, dict[str, Any]]] = {}
        for rollup in rollups:
            target = by_key[rollup["relation_key"]]["target"]
            if target not in target_maps:
                target_maps[target] = self._target_values_map(target)

        compiled = {}
        if formulas:
            from agntspace.collections.formula import evaluate, parse_formula
            compiled = {p["key"]: parse_formula(p["expression"]) for p in formulas}

        for item in items:
            values = item.get("values")
            if not isinstance(values, dict):
                values = {}
                item["values"] = values
            for rollup in rollups:
                relation = by_key[rollup["relation_key"]]
                target_map = target_maps[relation["target"]]
                refs = values.get(rollup["relation_key"]) or []
                if isinstance(refs, str):
                    refs = [refs]
                resolved = [target_map[r] for r in refs if r in target_map]
                numbers: list[float] = []
                if rollup["aggregation"] != "count":
                    for tvals in resolved:
                        raw = tvals.get(rollup["target_key"])
                        if isinstance(raw, bool):
                            continue  # bool is an int subclass — not a number here
                        if isinstance(raw, (int, float)):
                            numbers.append(raw)
                values[rollup["key"]] = self._aggregate(
                    rollup["aggregation"], numbers, len(resolved),
                )
            for form in formulas:
                values[form["key"]] = evaluate(compiled[form["key"]], values)

    # ── item CRUD ──────────────────────────────────────────────────

    def _derive_item_slug(self, collection_slug: str, title: str) -> str:
        """Item slug from title; numeric suffix on collision (titles repeat).

        The slug is the file name, so it is cut to a length a file name can
        have: ``_ITEM_SLUG_MAX`` everywhere, and less where this folder's own
        path leaves less room. Uncut, a long title made a file no computer
        could create (over 255 bytes), or one Windows could not open (a path
        over 259 characters). Only a NEW item is affected: an existing item
        keeps the slug it was created with, which is its identity.
        """
        items_dir = self._collection_dir(collection_slug) / "items"
        room = name_room(items_dir, ".md") - _ITEM_SLUG_SUFFIX_ROOM
        limit = max(_ITEM_SLUG_MIN, min(_ITEM_SLUG_MAX, room))
        base = trim_slug(derive_slug(title) or "item", limit)
        candidate = base
        n = 2
        while (items_dir / f"{candidate}.md").exists():
            candidate = f"{base}-{n}"
            n += 1
        return candidate

    def _read_item(self, collection_slug: str, item_slug: str) -> dict[str, Any]:
        path = self._collection_dir(collection_slug) / "items" / f"{item_slug}.md"
        if self._private(collection_slug, item_slug):
            raise KeyError("Unknown item")
        if not path.is_file():
            raise KeyError(
                f"unknown item {item_slug!r} in collection {collection_slug!r}"
            )
        post = frontmatter.load(str(path))
        meta = post.metadata or {}
        props = meta.get("properties")
        return {
            "slug": item_slug,
            "title": str(meta.get("title") or item_slug),
            "created_at": str(meta.get("created_at") or ""),
            "updated_at": str(meta.get("updated_at") or ""),
            # Read-side permissive: pass stored values through untouched.
            "values": dict(props) if isinstance(props, dict) else {},
            "body": post.content or "",
        }

    def _write_item(self, collection_slug: str, item: dict[str, Any]) -> None:
        post = frontmatter.Post(
            item.get("body") or "",
            slug=item["slug"],
            title=item["title"],
            created_at=item["created_at"],
            updated_at=item["updated_at"],
            properties=item["values"],
        )
        self._writer.write(
            self._item_path_logical(collection_slug, item["slug"]),
            frontmatter.dumps(post),
            versioned=False,
            trust_reason=_TRUST_REASON,
        )
        # Write-through to the index — the single chokepoint both
        # create_item and update_item flow through.
        self._index_upsert_failsoft(collection_slug, item)

    def _prepare_new_item(
        self,
        collection_slug: str,
        schema: dict[str, Any],
        *,
        title: str,
        values: dict[str, Any] | None,
        body: str,
    ) -> dict[str, Any]:
        """The item ``create_item`` is about to write, checked, not written.

        Every check a create makes before it writes lives here, so the
        write and ``item_write_preview`` cannot decide differently.
        """
        clean_title = str(title or "").strip()
        if not clean_title:
            raise ValueError("item title must be non-empty")
        coerced = validate_item_values(schema["properties"], values)
        self._validate_relation_values(schema, coerced)
        now = _now_iso()
        return {
            "slug": self._derive_item_slug(collection_slug, clean_title),
            "title": clean_title,
            "created_at": now,
            "updated_at": now,
            "values": coerced,
            "body": str(body or ""),
        }

    def _apply_item_changes(
        self,
        schema: dict[str, Any],
        item: dict[str, Any],
        *,
        title: str | None,
        values: dict[str, Any] | None,
        body: str | None,
    ) -> bool:
        """Put a new title / values / body onto ``item`` in memory and say
        whether anything moved. Nothing is written here.

        A value equal to the stored one is not a change. Shared by
        ``update_item_reporting`` and ``item_write_preview``.
        """
        changed = False
        if title is not None:
            clean = str(title).strip()
            if not clean:
                raise ValueError("item title must be non-empty")
            if clean != item["title"]:
                item["title"] = clean
                changed = True
        if values is not None:
            coerced = validate_item_values(schema["properties"], values)
            self._validate_relation_values(schema, coerced)
            missing = object()
            moved = {
                k: v for k, v in coerced.items()
                if item["values"].get(k, missing) != v
            }
            if moved:
                item["values"].update(moved)
                changed = True
        if body is not None and body != item["body"]:
            item["body"] = body
            changed = True
        return changed

    def item_write_preview(
        self,
        collection_slug: str,
        *,
        properties: list[dict[str, Any]] | None = None,
    ) -> Callable[..., str]:
        """A function that says what writing one item would do. It writes nothing.

        ``judge(item_slug, title=..., values=..., body=...)`` answers
        ``"create"`` (``item_slug`` is ``None``), ``"update"`` or
        ``"unchanged"`` through the same checks ``create_item`` and
        ``update_item_reporting`` make, and raises what they would raise:
        an item that is not there, a file this computer cannot open, a
        value the schema refuses.

        ``properties`` is the schema to judge against when the caller is
        about to change it, or the collection does not exist yet: an
        import previews against the schema its run would write. ``None``
        reads the collection's own. The schema is read once, here, so a
        schema that cannot be used fails this call and not every row.
        """
        collection_slug = _validate_slug(collection_slug, kind="collection")
        if properties is None:
            schema = self._read_schema(collection_slug)
        else:
            schema = {
                "slug": collection_slug,
                "name": collection_slug,
                "properties": normalize_properties(properties),
            }
        items_dir = self._collection_dir(collection_slug) / "items"

        def judge(
            item_slug: str | None,
            *,
            title: str | None = None,
            values: dict[str, Any] | None = None,
            body: str | None = None,
        ) -> str:
            if not item_slug:
                item = self._prepare_new_item(
                    collection_slug, schema, title=title or "", values=values,
                    body=body or "")
                blocked = new_file_error(items_dir / f"{item['slug']}.md")
                if blocked is not None:
                    raise blocked
                return "create"
            item = self._read_item(
                collection_slug, _validate_slug(item_slug, kind="item"))
            moved = self._apply_item_changes(
                schema, item, title=title, values=values, body=body)
            return "update" if moved else "unchanged"

        return judge

    def create_item(
        self,
        collection_slug: str,
        *,
        title: str,
        values: dict[str, Any] | None = None,
        body: str = "",
    ) -> dict[str, Any]:
        collection_slug = _validate_slug(collection_slug, kind="collection")
        schema = self._read_schema(collection_slug)  # KeyError → 404 if missing
        item = self._prepare_new_item(
            collection_slug, schema, title=title, values=values, body=body)
        self._write_item(collection_slug, item)
        self._emit(
            "collection_item_created",
            f"Added '{item['title']}' to collection '{schema['name']}'",
            details={"collection": collection_slug, "item": item["slug"]},
        )
        # After the write, so computed keys never land in frontmatter.
        self._enrich_computed(collection_slug, schema, [item])
        return item

    def list_items(
        self,
        collection_slug: str,
        *,
        limit: int = 200,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Items newest-first. Rule 20: ``total`` is the TRUE on-disk count
        of the filtered universe, never ``len(items)`` after slicing.

        Read path (Phase 2): when the collections.db index is wired, one
        ``os.scandir`` mtime reconcile brings the index in line with the
        on-disk truth (hand-edits/adds/deletes in Obsidian win within this
        same call), then the page + count are served from SQL — O(changed
        files re-parsed) instead of O(every file frontmatter-parsed). Any
        index failure falls back to the legacy file walk, byte-identical
        output (both paths share the ``created_at DESC, slug DESC``
        deterministic ordering — locked by the parity test).
        """
        collection_slug = _validate_slug(collection_slug, kind="collection")
        schema = self._read_schema(collection_slug)  # existence gate → KeyError 404
        items_dir = self._collection_dir(collection_slug) / "items"
        limit = max(1, min(int(limit), _ITEM_LIST_HARD_CAP))
        offset = max(0, int(offset))

        if self._index is not None and not self._private(collection_slug, tree=True):
            try:
                self._reconcile_index(collection_slug, items_dir)
                page = self._index.page(collection_slug, limit=limit, offset=offset)
                total = self._index.count(collection_slug)
                self._enrich_computed(collection_slug, schema, page)
                return {
                    "items": page,
                    "total": total,
                    "has_more": offset + len(page) < total,
                }
            except Exception as exc:  # noqa: BLE001 — broken index NEVER blanks the list
                log.warning(
                    "collections index read failed for %s — falling back to file walk: %s",
                    collection_slug, exc,
                )

        all_items: list[dict[str, Any]] = []
        if items_dir.is_dir():
            for path in items_dir.glob("*.md"):
                if not path.is_file() or self._private(collection_slug, path.stem):
                    continue
                try:
                    all_items.append(self._read_item(collection_slug, path.stem))
                except Exception as exc:  # noqa: BLE001 — one corrupt item never blanks the list
                    log.warning("skipping unreadable item %s: %s", path, exc)
        # Deterministic tie-break (slug) so the legacy walk and the index
        # path order identically when created_at values collide.
        all_items.sort(key=lambda i: (i.get("created_at") or "", i["slug"]), reverse=True)
        total = len(all_items)
        page = all_items[offset:offset + limit]
        # Trim bodies for list payloads — the detail route returns the full body.
        for it in page:
            body = it.pop("body", "")
            it["body_preview"] = body[:200]
        self._enrich_computed(collection_slug, schema, page)
        return {
            "items": page,
            "total": total,
            "has_more": offset + len(page) < total,
        }

    def get_item(self, collection_slug: str, item_slug: str) -> dict[str, Any]:
        collection_slug = _validate_slug(collection_slug, kind="collection")
        item_slug = _validate_slug(item_slug, kind="item")
        schema = self._read_schema(collection_slug)
        item = self._read_item(collection_slug, item_slug)
        self._enrich_computed(collection_slug, schema, [item])
        return item

    def item_file_state(self, collection_slug: str, item_slug: str) -> dict[str, Any]:
        """Whether an item's file can be read on this computer, and if not, why.

        ``_read_item`` answers "unknown item" both for an item that was
        removed and for one whose file is on the disk at a path this
        computer cannot open. A caller that has to explain the failure asks
        here: ``{"state": "ok" | "missing" | "path_too_long", ...}`` with the
        measured length and the limit (``vault.path_limits.file_state``).
        """
        collection_slug = _validate_slug(collection_slug, kind="collection")
        item_slug = _validate_slug(item_slug, kind="item")
        if self._private(collection_slug, item_slug):
            return {"state": "missing"}
        return file_state(self._collection_dir(collection_slug) / "items" / f"{item_slug}.md")

    def update_item(
        self,
        collection_slug: str,
        item_slug: str,
        *,
        title: str | None = None,
        values: dict[str, Any] | None = None,
        body: str | None = None,
    ) -> dict[str, Any]:
        """Partial update. ``values`` merges per-key (only provided keys are
        validated + overwritten); ``title`` / ``body`` replace when provided.
        """
        return self.update_item_reporting(
            collection_slug, item_slug, title=title, values=values, body=body)[0]

    def update_item_reporting(
        self,
        collection_slug: str,
        item_slug: str,
        *,
        title: str | None = None,
        values: dict[str, Any] | None = None,
        body: str | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """``update_item``, plus whether anything was actually written.

        A value equal to the one already stored is not a change: the file
        is left alone, ``updated_at`` does not move and no event is
        emitted. A re-synced import calls this for every row, and most rows
        have not moved — rewriting them all re-indexed thousands of
        unchanged files and reported each as an update.
        """
        collection_slug = _validate_slug(collection_slug, kind="collection")
        item_slug = _validate_slug(item_slug, kind="item")
        schema = self._read_schema(collection_slug)
        item = self._read_item(collection_slug, item_slug)
        changed = self._apply_item_changes(
            schema, item, title=title, values=values, body=body)
        if changed:
            item["updated_at"] = _now_iso()
            self._write_item(collection_slug, item)
            self._emit(
                "collection_item_updated",
                f"Updated '{item['title']}' in collection '{schema['name']}'",
                details={"collection": collection_slug, "item": item_slug},
            )
        # After the write, so computed keys never land in frontmatter.
        self._enrich_computed(collection_slug, schema, [item])
        return item, changed

    def delete_item(self, collection_slug: str, item_slug: str) -> dict[str, Any]:
        """Idempotent item deletion (phantom-cleanup shape)."""
        collection_slug = _validate_slug(collection_slug, kind="collection")
        item_slug = _validate_slug(item_slug, kind="item")
        self._read_schema(collection_slug)
        path = self._collection_dir(collection_slug) / "items" / f"{item_slug}.md"
        if self._private(collection_slug, item_slug):
            raise KeyError("Unknown item")
        if not path.is_file():
            # Phantom shape — but still drop any orphaned index row so a
            # file deleted out-of-band can't leave a ghost in the index.
            self._index_delete_failsoft(collection_slug, item_slug)
            return {"deleted": False, "slug": item_slug, "reason": "not_found"}
        path.unlink()
        self._index_delete_failsoft(collection_slug, item_slug)
        self._emit(
            "collection_item_deleted",
            f"Deleted item '{item_slug}' from collection '{collection_slug}'",
            details={"collection": collection_slug, "item": item_slug},
        )
        return {"deleted": True, "slug": item_slug}
