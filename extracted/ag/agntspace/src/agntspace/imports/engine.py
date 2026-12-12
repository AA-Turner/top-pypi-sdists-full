"""ImportEngine — drives (RawDataset + Profile) → AgntSpace substrates.

The generic, source-agnostic write-side: collection items, knowledge-graph
entities/triples, Finance ledger entries, and tasks — exactly what to write is
declared by the profile, not hardcoded. Two-phase (``plan`` dry-run /
``apply`` commit), idempotent on each row's stable id via a profile-scoped
id-map, batch-resilient (one bad row logs+skips, never kills the run).

This is the generalization of the original ENTI importer's back-half: the
ENTI specifics now live entirely in a profile.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections import Counter
from pathlib import Path
from typing import Any

from agntspace.collections.schemas import MAX_OPTIONS_PER_PROPERTY, derive_slug
from agntspace.finance.dates import txn_date_problem
from agntspace.imports.adapters.base import RawDataset, RawTable
from agntspace.imports.evidence import evidence_text
from agntspace.imports.failures import RowFailures, table_failure
from agntspace.imports.fill import (
    FILL_FIELDS,
    FillPlan,
    FillValues,
    apply_plan_to_new,
    plan_fill,
    resolve_fill,
)
from agntspace.imports.idmap import IdMap
from agntspace.imports.profile import AggregateEngine, LookupEngine, Profile, auto_profiles

log = logging.getLogger(__name__)

__all__ = ["ImportEngine"]


def _row_hash(row: dict[str, Any]) -> str:
    blob = json.dumps({k: row.get(k) for k in sorted(row)}, ensure_ascii=False, default=str)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]  # noqa: S324 — id key, not security


def _fingerprint(*parts: Any) -> str:
    """Hash the mapped CONTENT of a row -- the fields that, if edited at the
    source, should rewrite the imported record. Distinct from the row's stable
    identity (which never changes): the fingerprint tells a re-import that this
    row's values moved, so it updates instead of dedup-skipping. Parts are
    joined on a control char that cannot occur in normal field text, so field
    boundaries are unambiguous (\"ab\",\"c\" != \"a\",\"bc\")."""
    sep = chr(31)  # ASCII unit separator
    blob = sep.join("" if p is None else str(p) for p in parts)
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()[:16]  # noqa: S324 -- change-detect, not security


def _money(value: Any) -> str:
    if value is None or value == "":
        return "0.00"
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def _schema_shape(properties: list[dict[str, Any]]) -> list[tuple[Any, ...]]:
    """A property list reduced to what a schema write would change."""
    return [
        (p.get("key"), p.get("name"), p.get("type"), tuple(p.get("options") or ()))
        for p in properties
    ]


def _merge_schema(current: list[dict[str, Any]],
                  declared: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The collection's schema after an import: every property it had, with
    the import's own definitions for the keys the import declares, and the
    import's new keys appended. A key the import does not declare is someone
    else's and is kept exactly as it is, in place."""
    by_key = {p.get("key"): p for p in declared}
    merged = [
        {**p, **by_key[p.get("key")]} if p.get("key") in by_key else p
        for p in current
    ]
    have = {p.get("key") for p in current}
    merged.extend(p for p in declared if p.get("key") not in have)
    return merged


class ImportEngine:
    def __init__(
        self,
        *,
        collections: Any | None = None,
        knowledge_graph: Any | None = None,
        finance_ledger: Any | None = None,
        merchant_resolver: Any | None = None,
        task_service: Any | None = None,
        project_service: Any | None = None,
        vault_paths: Any | None = None,
        writer: Any | None = None,
        contract: Any | None = None,
        decisions: Any | None = None,
        activity: Any | None = None,
    ) -> None:
        self._collections = collections
        self._graph = knowledge_graph
        self._ledger = finance_ledger
        self._merchants = merchant_resolver
        self._tasks = task_service
        self._projects = project_service
        self._paths = vault_paths
        self._writer = writer
        self._contract = contract
        self._decisions = decisions
        self._activity = activity

    # ── helpers ──

    def _idmap_path(self, profile: Profile) -> Path:
        base = Path("import-idmap")
        if self._paths is not None and hasattr(self._paths, "resolve"):
            try:
                base = Path(self._paths.resolve("system")) / "imports"
            except Exception:  # noqa: BLE001
                base = Path("import-idmap")
        slug = derive_slug(profile.name) or "import"
        return base / f"{slug}-idmap.json"

    def _scopes(self, profile: Profile, override: dict[str, bool] | None) -> dict[str, bool]:
        scopes = {"collection": True, "graph": bool(profile.graph),
                  "finance": bool(profile.finance), "tasks": bool(profile.tasks)}
        scopes.update({k: bool(v) for k, v in (profile.scopes or {}).items()})
        if override:
            scopes.update({k: bool(v) for k, v in override.items()})
        return scopes

    @staticmethod
    def _resolve_value(row: dict[str, Any], source: dict[str, Any] | None,
                       lookups: LookupEngine, profile: Profile,
                       aggregates: AggregateEngine | None = None) -> Any:
        if not source:
            return ""
        kind = source.get("kind", "column")
        if kind == "const":
            return source.get("const", "")
        if kind == "lookup":
            hops = profile.lookups.get(source.get("lookup", ""), [])
            return lookups.resolve(row, hops)
        if kind == "aggregate":
            return aggregates.resolve(row, source.get("aggregate", "")) if aggregates else ""
        return row.get(source.get("column", ""), "")

    def _row_id(self, row: dict[str, Any], id_column: str | None) -> str:
        if id_column:
            v = row.get(id_column)
            if v is not None and str(v).strip() != "":
                return str(v)
        return _row_hash(row)

    def _title(self, row: dict[str, Any], cols: list[str]) -> str:
        for c in cols:
            v = row.get(c)
            if v is not None and str(v).strip():
                return str(v).strip()
        return ""

    # ── PLAN ──

    def plan(self, dataset: RawDataset, profile: Profile,
             *, scopes: dict[str, bool] | None = None) -> dict[str, Any]:
        problems = profile.validate(dataset)
        active = self._scopes(profile, scopes)
        idmap = IdMap(self._idmap_path(profile)).load()
        coll = profile.collection
        ctable = dataset.table(coll.get("table", "")) if coll.get("table") else None

        # `new` / `update` are id-map counts: rows this profile has not, or
        # has, imported before. They cost nothing and say nothing about
        # what a run would WRITE (a known row whose values did not move is
        # left alone; one whose item cannot be read is skipped). The
        # measured answer is `preview_collection`.
        new = upd = 0
        samples: list[dict[str, str]] = []
        if ctable is not None:
            id_col = coll.get("id_column")
            title_cols = coll.get("title_columns", [])
            for row in ctable.rows:
                rid = self._row_id(row, id_col)
                if idmap.has("item", rid):
                    upd += 1
                else:
                    new += 1
                if len(samples) < 8:
                    samples.append({"title": self._title(row, title_cols) or f"(row {rid})"})

        fin = profile.finance or {}
        fin_table = dataset.table(fin.get("table", "")) if fin.get("table") else None
        tasks = profile.tasks or {}
        tasks_table = dataset.table(tasks.get("table", "")) if tasks.get("table") else None

        return {
            "profile": profile.name,
            "valid": not problems,
            "problems": problems,
            "scopes": active,
            "collection": {
                "slug": coll.get("slug"),
                "total": len(ctable.rows) if ctable else 0,
                "new": new, "update": upd,
                "aggregates": sorted(profile.aggregates.keys()),
                "enabled": active.get("collection", True),
            },
            "graph": {
                "taxonomy_tables": len((profile.graph or {}).get("taxonomy", [])),
                "enabled": active.get("graph", False),
            },
            "finance": {
                "total": len(fin_table.rows) if fin_table else 0,
                "enabled": active.get("finance", False),
            },
            "tasks": {
                "total": len(tasks_table.rows) if tasks_table else 0,
                "enabled": active.get("tasks", False),
            },
            "samples": samples,
        }

    async def preview_collection(self, dataset: RawDataset,
                                 profile: Profile) -> dict[str, Any] | None:
        """The collection half of an import, MEASURED, with nothing written.

        The apply's own loop with every write withheld: how many items a
        run would create, update, leave unchanged and fail to write, and
        which rows those last ones are. Before this the preview counted
        rows the id-map knew as "update": measured 2026-12-11, it said
        3,189 to update where the run changed none and skipped three.

        ``None`` when there is no collections service that can answer
        without writing. A preview that cannot measure says nothing.
        """
        if self._collections is None or not hasattr(self._collections, "item_write_preview"):
            return None
        idmap = IdMap(self._idmap_path(profile)).load()  # read, never saved
        lookups = LookupEngine(dataset)
        aggregates = AggregateEngine(dataset, lookups, profile)
        from agntspace.infra.sync_offload import run_sync_service

        # Thousands of item files are read: off the loop, like the apply.
        return await run_sync_service(
            self._apply_collection, dataset, profile, lookups, aggregates, idmap,
            {"collection": True, "graph": False}, dry_run=True)

    # ── APPLY ──

    async def apply(self, dataset: RawDataset, profile: Profile,
                    *, scopes: dict[str, bool] | None = None) -> dict[str, Any]:
        problems = profile.validate(dataset)
        if problems:
            return {"ok": False, "problems": problems}
        if self._writer is not None:
            from agntspace.activity.scoped import scoped_operation

            async with scoped_operation(
                writer=self._writer, contract=self._contract, decisions=self._decisions,
                activity=self._activity, actor="librarian", action_type="data_import",
                action_target=f"collections/{profile.collection.get('slug', '')}",
                reason="data_import", scope_prefix="import",
                rationale=f"Imported data via profile '{profile.name}'", caller="import",
            ) as handle:
                summary = await self._apply_inner(dataset, profile, scopes)
                handle.extra_details.update({"profile": profile.name})
                return summary
        return await self._apply_inner(dataset, profile, scopes)

    # ── whole-database "import everything" (one Collection per table) ──

    def auto_plan(self, dataset: RawDataset) -> dict[str, Any]:
        """Preview a zero-config import of EVERY table → a Collection each."""
        profiles = auto_profiles(dataset)
        tables = []
        for prof in profiles:
            p = self.plan(dataset, prof)
            c = p["collection"]
            tables.append({"table": prof.collection["table"], "slug": c["slug"],
                           "total": c["total"], "new": c["new"], "update": c["update"]})
        return {
            "mode": "auto_all",
            "tables": tables,
            "total_tables": len(tables),
            "total_rows": sum(t["total"] for t in tables),
        }

    async def auto_apply(self, dataset: RawDataset) -> dict[str, Any]:
        """Import EVERY table as its own Collection, in one correlation scope.

        The zero-hassle path: no table-picking, no column-mapping — each table
        becomes a browsable Collection (a detected id column drives idempotent
        re-sync). Per-table failures are isolated; the rest still import.
        """
        profiles = auto_profiles(dataset)

        async def _run() -> dict[str, Any]:
            tables = []
            for prof in profiles:
                try:
                    summary = await self._apply_inner(dataset, prof, {"collection": True})
                    c = summary.get("collection", {})
                    entry = {"table": prof.collection["table"], "slug": c.get("collection_slug"),
                             "created": c.get("created", 0), "updated": c.get("updated", 0),
                             "unchanged": c.get("unchanged", 0),
                             "failed": c.get("failed", 0)}
                    if c.get("failures"):
                        entry["failures"] = c["failures"]
                    tables.append(entry)
                except Exception as exc:  # noqa: BLE001 — one bad table never kills the run
                    log.warning("auto-import: table %s failed", prof.collection.get("table"),
                                exc_info=True)
                    # No row of this table was written. `table_failed` says so;
                    # a row count of -1 was the old signal, and a count that is
                    # not a count reads as a number to whoever prints it.
                    tables.append({"table": prof.collection["table"], "slug": None,
                                   "created": 0, "updated": 0, "unchanged": 0, "failed": 0,
                                   "table_failed": True, **table_failure(exc)})
            return {
                "ok": True, "mode": "auto_all", "tables": tables,
                "total_tables": len(tables),
                "created": sum(t["created"] for t in tables),
                "updated": sum(t["updated"] for t in tables),
                "unchanged": sum(t["unchanged"] for t in tables),
            }

        if self._writer is not None:
            from agntspace.activity.scoped import scoped_operation

            async with scoped_operation(
                writer=self._writer, contract=self._contract, decisions=self._decisions,
                activity=self._activity, actor="librarian", action_type="data_import",
                action_target="collections", reason="data_import_auto_all",
                scope_prefix="import", rationale="Imported all tables from a database",
                caller="import",
            ):
                return await _run()
        return await _run()

    async def _apply_inner(self, dataset: RawDataset, profile: Profile,
                           scopes: dict[str, bool] | None) -> dict[str, Any]:
        active = self._scopes(profile, scopes)
        idmap = IdMap(self._idmap_path(profile)).load()
        lookups = LookupEngine(dataset)
        aggregates = AggregateEngine(dataset, lookups, profile)
        summary: dict[str, Any] = {"ok": True, "profile": profile.name, "scopes": active}

        # Bulk-import entity resolution must NOT run the O(n) SequenceMatcher
        # fuzzy tier per add — on a large live graph that's O(n²) and was the
        # 14-minute cost of a graph-scope import. Import data is canonical, so
        # exact slug/alias matching (tiers 1-2) is both faster AND more correct
        # (no fuzzy over-merge of distinct names). Same save/restore pattern the
        # graph engine uses for its own bulk ops (graph.py rebuild paths).
        graph_active = active.get("graph", False) and self._graph is not None
        registry = getattr(self._graph, "registry", None) if graph_active else None
        prior_fuzzy = getattr(registry, "_fuzzy_disabled", None) if registry is not None else None
        if registry is not None:
            registry._fuzzy_disabled = True  # noqa: SLF001
        try:
            if active.get("collection", True) or active.get("graph", False):
                if graph_active:
                    # The knowledge graph is touched from the event loop
                    # everywhere else; keep its writes there.
                    summary["collection"] = self._apply_collection(
                        dataset, profile, lookups, aggregates, idmap, active)
                else:
                    # Thousands of item files: off the loop, behind the same
                    # per-loop lock every other sync vault service uses, so
                    # the server keeps answering while they are written.
                    from agntspace.infra.sync_offload import run_sync_service

                    summary["collection"] = await run_sync_service(
                        self._apply_collection, dataset, profile, lookups,
                        aggregates, idmap, active)
            if active.get("graph", False):
                summary["graph"] = self._apply_taxonomy(dataset, profile)
        finally:
            if registry is not None and prior_fuzzy is not None:
                registry._fuzzy_disabled = prior_fuzzy  # noqa: SLF001

        if active.get("finance", False):
            summary["finance"] = await self._apply_finance(dataset, profile, lookups, aggregates, idmap)
        if active.get("tasks", False):
            summary["tasks"] = self._apply_tasks(dataset, idmap, profile)

        if self._graph is not None and hasattr(self._graph, "save"):
            try:
                self._graph.save(force=True)
            except Exception:  # noqa: BLE001
                log.warning("graph save failed after import", exc_info=True)
        idmap.save()
        return summary

    # ── collection (+ per-instance graph edges) ──

    def _build_properties(self, table: RawTable, profile: Profile,
                          lookups: LookupEngine,
                          aggregates: AggregateEngine) -> list[dict[str, Any]]:
        props: list[dict[str, Any]] = []
        declared_cols: set[str] = set()
        for raw in profile.collection.get("properties", []):
            src = raw.get("source", {})
            if src.get("kind", "column") == "column":
                declared_cols.add(src.get("column", ""))
            prop = {"key": raw["key"], "name": raw.get("name", raw["key"]), "type": raw.get("type", "text")}
            if prop["type"] in ("select", "multi_select"):
                distinct: list[str] = []
                seen: set[str] = set()
                for row in table.rows:
                    val = self._resolve_value(row, src, lookups, profile, aggregates)
                    for piece in (str(val).split(",") if prop["type"] == "multi_select" else [str(val)]):
                        s = piece.strip()
                        if s and s not in seen:
                            seen.add(s)
                            distinct.append(s)
                distinct.extend(o for o in raw.get("extra_options", []) if o not in seen)
                if not distinct or len(distinct) > MAX_OPTIONS_PER_PROPERTY:
                    prop["type"] = "text"
                else:
                    prop["options"] = distinct
            props.append(prop)
        # infer_unmapped → add a text property for every still-unmapped column
        if profile.collection.get("infer_unmapped", False):
            from agntspace.imports.profile import _safe_key

            for i, col in enumerate(table.columns):
                if col.name in declared_cols:
                    continue
                props.append({"key": _safe_key(col.name, i), "name": col.name, "type": "text",
                              "source": {"kind": "column", "column": col.name}})
        return props

    def _apply_collection(self, dataset: RawDataset, profile: Profile, lookups: LookupEngine,
                          aggregates: AggregateEngine, idmap: IdMap,
                          active: dict[str, bool], *, dry_run: bool = False) -> dict[str, Any]:
        """Write the collection's items. With ``dry_run``, count what a run
        would do instead: the same loop and the same per-item decision,
        with every write withheld (schema, items, id-map, graph).
        """
        coll = profile.collection
        slug = coll.get("slug") or derive_slug(coll.get("name", "imported"))
        table = dataset.table(coll.get("table", ""))
        if table is None:
            return {"created": 0, "updated": 0, "failed": 0, "skipped": "table missing"}

        want_coll = active.get("collection", True)
        want_graph = active.get("graph", False) and self._graph is not None and not dry_run
        props = self._build_properties(table, profile, lookups, aggregates)
        # property key → source spec (declared + inferred), for per-row value resolution
        src_by_key = {p["key"]: p.get("source") for p in props if p.get("source")}
        for raw in coll.get("properties", []):
            src_by_key[raw["key"]] = raw.get("source")
        prop_types = {p["key"]: p["type"] for p in props}

        judge: Any = None  # dry run: what writing one item would do
        planned: list[dict[str, Any]] | None = None  # dry run: the schema, if it would change
        # dry run: rows this pass would create, by source id. A second row
        # with the same id meets the item the first one made.
        would_create: dict[str, tuple[str, dict[str, Any], str]] = {}
        if want_coll and self._collections is not None:
            schema_props = [{k: v for k, v in p.items() if k != "source"} for p in props]
            try:
                current = self._collections.get_collection(slug).get("properties") or []
                # The import owns the keys it declares and no others. Writing
                # its own list over the schema dropped every property a person
                # had added to the collection by hand, and rewrote the schema
                # on every run whether or not anything had moved.
                merged = _merge_schema(current, schema_props)
                if _schema_shape(merged) != _schema_shape(current):
                    if dry_run:
                        planned = merged
                    else:
                        self._collections.update_collection(slug, properties=merged)
            except KeyError:
                if dry_run:
                    planned = schema_props
                else:
                    self._collections.create_collection(
                        coll.get("name", slug), description=coll.get("description", ""),
                        properties=schema_props,
                    )
            if dry_run:
                # Rows are judged against the schema the run would leave
                # behind: the merged one, or the new collection's.
                judge = self._collections.item_write_preview(slug, properties=planned)

        id_col = coll.get("id_column")
        title_cols = coll.get("title_columns", [])
        body_col = coll.get("body_column")
        ginst = (profile.graph or {}).get("instances") if want_graph else None
        created = updated = unchanged = failed = gtri = 0
        can_report = hasattr(self._collections, "update_item_reporting")
        failures = RowFailures()

        for row in table.rows:
            # What the failure record needs, set before anything can raise.
            rid = title = ""
            existing = None
            try:
                rid = self._row_id(row, id_col)
                title = self._title(row, title_cols) or f"row-{rid}"
                values: dict[str, Any] = {}
                for key, src in src_by_key.items():
                    val = self._resolve_value(row, src, lookups, profile, aggregates)
                    if prop_types.get(key) == "multi_select":
                        values[key] = [s.strip() for s in str(val).split(",") if s.strip()]
                    else:
                        values[key] = val
                body = str(row.get(body_col) or "") if body_col else ""

                if want_coll and self._collections is not None:
                    existing = idmap.get("item", rid)
                    # The body is this import's to write only where the
                    # source HAS one. With no body column mapped, or an
                    # empty cell in it, passing "" here erased whatever
                    # notes a person had typed into the item.
                    new_body = body if (body_col and body.strip()) else None
                    if dry_run:
                        first = would_create.get(rid)
                        if existing:
                            outcome = judge(existing, title=title, values=values, body=new_body)
                        elif first is None:
                            outcome = judge(None, title=title, values=values, body=body)
                            would_create[rid] = (title.strip(), values, body)
                        else:
                            moved = (title.strip() != first[0] or values != first[1]
                                     or (new_body is not None and new_body != first[2]))
                            outcome = "update" if moved else "unchanged"
                        if outcome == "create":
                            created += 1
                        elif outcome == "update":
                            updated += 1
                        else:
                            unchanged += 1
                    elif existing:
                        if can_report:
                            _item, changed = self._collections.update_item_reporting(
                                slug, existing, title=title, values=values, body=new_body)
                        else:
                            self._collections.update_item(
                                slug, existing, title=title, values=values, body=new_body)
                            changed = True
                        if changed:
                            updated += 1
                        else:
                            unchanged += 1
                    else:
                        item = self._collections.create_item(slug, title=title, values=values, body=body)
                        idmap.put("item", rid, item["slug"])
                        created += 1

                if ginst:
                    etype = ginst.get("entity_type", "belonging")
                    self._register(title, etype)
                    for edge in ginst.get("edges", []):
                        obj = self._resolve_value(row, edge.get("object"), lookups, profile, aggregates)
                        if obj and str(obj).strip():
                            if self._add_triple(title, etype, edge.get("predicate", "related_to"),
                                                 str(obj).strip(), edge.get("object_type", "concept")):
                                gtri += 1
            except Exception as exc:  # noqa: BLE001 — one bad row never kills the batch
                failed += 1
                log.warning("import: collection row failed", exc_info=True)
                # The row is named and its cause recorded HERE, where the
                # exception and the item it was for are both still known.
                failures.add(rid, title, exc, item_state=self._item_state(slug, existing))

        summary: dict[str, Any] = {"collection_slug": slug, "created": created,
                                   "updated": updated, "unchanged": unchanged,
                                   "failed": failed}
        if dry_run:
            # A preview does not count graph edges. No key says so; a 0
            # would read as "none would be added".
            summary["dry_run"] = True
        else:
            summary["graph_triples"] = gtri
        return failures.into(summary)

    def _item_state(self, slug: str, item_slug: str | None) -> dict[str, Any] | None:
        """What the collection can measure about an existing item's file.

        Separates "the item was removed" from "its file is there, at a path
        this computer cannot open". Never raises: it runs inside a failure.
        """
        if not item_slug or not hasattr(self._collections, "item_file_state"):
            return None
        try:
            return self._collections.item_file_state(slug, item_slug)
        except Exception:  # noqa: BLE001 - explaining a failure must not become one
            return None

    # ── graph taxonomy ──

    def _register(self, name: str, etype: str) -> bool:
        if not name or self._graph is None:
            return False
        try:
            self._graph.add_entity(name, entity_type=etype, authority="explicit")
            return True
        except Exception:  # noqa: BLE001
            return False

    def _add_triple(self, subj: str, subj_type: str, pred: str, obj: str, obj_type: str) -> bool:
        if self._graph is None:
            return False
        try:
            tid = self._graph.add_triple(
                subj, pred, obj, authority="explicit", epistemic_status="verified",
                confidence=0.95, subject_type=subj_type, object_type=obj_type,
                source_file="data-import",
            )
            return tid is not None and tid >= 0
        except Exception:  # noqa: BLE001
            return False

    def _apply_taxonomy(self, dataset: RawDataset, profile: Profile) -> dict[str, Any]:
        if self._graph is None:
            return {"entities": 0, "triples": 0, "skipped": "no graph"}
        ents = tri = 0
        for spec in (profile.graph or {}).get("taxonomy", []):
            table = dataset.table(spec.get("table", ""))
            if table is None:
                continue
            etype = spec.get("entity_type", "category")
            pred = spec.get("predicate", "subcategory_of")
            parent = spec.get("parent")
            pindex = {}
            if parent:
                ptable = dataset.table(parent.get("table", ""))
                if ptable is not None:
                    pindex = ptable.index_by(parent.get("key", ""))
            for row in table.rows:
                cname = str(row.get(spec.get("name_column", "")) or "").strip()
                if not cname:
                    continue
                if self._register(cname, etype):
                    ents += 1
                if parent:
                    prow = pindex.get(row.get(parent.get("fk", "")))
                    pname = str(prow.get(parent.get("name", "")) if prow else "").strip()
                    if pname and self._add_triple(cname, etype, pred, pname, etype):
                        tri += 1
        return {"entities": ents, "triples": tri}

    # ── finance ──

    async def preview_finance(self, dataset: RawDataset, profile: Profile) -> dict[str, Any]:
        """What an apply would do to the ledger — measured, nothing written.

        Runs the same loop as the apply with every write withheld (no
        commit, no retire, no fill, no merchant created, no id-map change),
        so the counts are the apply's own decisions rather than an estimate:
        rows it would add, rows it would retire and re-commit because the
        source changed, and how many stored rows each ``fill`` field would
        complete.
        """
        idmap = IdMap(self._idmap_path(profile)).load()
        lookups = LookupEngine(dataset)
        aggregates = AggregateEngine(dataset, lookups, profile)
        return await self._apply_finance(
            dataset, profile, lookups, aggregates, idmap, dry_run=True)

    async def _apply_finance(self, dataset: RawDataset, profile: Profile,
                             lookups: LookupEngine, aggregates: AggregateEngine,
                             idmap: IdMap, *, dry_run: bool = False) -> dict[str, Any]:
        fin = profile.finance or {}
        table = dataset.table(fin.get("table", ""))
        if table is None or self._ledger is None:
            return {"committed": 0, "updated": 0, "failed": 0, "skipped": "no table/ledger"}
        from agntspace.finance.types import (
            MERCHANT_SOURCE_IMPORTED,
            LineItem,
            Transaction,
            TransactionStatus,
        )

        id_col = fin.get("id_column")
        date_col = fin.get("date_column", "")
        amount_col = fin.get("amount_column", "")
        tax_col = fin.get("tax_column")
        currency_col = fin.get("currency_column")
        currency_const = fin.get("currency_const", "SEK")
        link_via = fin.get("link_via")
        prefix = fin.get("item_code_prefix", "import-row-")
        notes_cols = fin.get("notes_columns", [])
        merchant_lookup = fin.get("merchant_lookup")
        # Money-flow direction. Absent config keeps every row `expense`,
        # which is what this importer did before the axis was mapped — and
        # is why 3.68M SEK of salary counted as spending on this vault.
        type_lookup = fin.get("type_lookup")
        # Capital vs operating, a plain column on the transaction row.
        spend_kind_column = fin.get("spend_kind_column")
        spend_kind_map = fin.get("spend_kind_map") or {}
        type_map = fin.get("type_map") or {}
        type_default = str(fin.get("type_default") or "expense")
        # The line-item DESCRIPTION is the actual thing bought (resolved from the
        # linked item via a lookup), NOT an accounting tag like OPEX/CAPEX —
        # those belong in notes. category_lookup optionally classifies the line.
        description_lookup = fin.get("description_lookup")
        category_lookup = fin.get("category_lookup")
        merchant_cache: dict[str, str] = {}
        unmapped_types: set[str] = set()
        unmapped_kinds: set[str] = set()
        committed = updated = unchanged = adopted = failed = retyped = 0
        # Source dates that could not be used, by reason. Reported, never
        # silently swallowed — a row that arrives undated because its cell was
        # garbage is a different fact from one whose source had no date.
        undated_reasons: Counter[str] = Counter()
        rekinded = 0
        can_retire = hasattr(self._ledger, "soft_delete_transaction")
        # Completing rows in place (see imports/fill.py). Nothing resolved
        # from this block enters the fingerprint below — that is the whole
        # point: mapping one more column must never make a stored row look
        # edited, because the edited path retires it.
        fill_spec = fin.get("fill") or None
        known_projects = self._known_project_slugs() if fill_spec else None
        # What to do with a row whose mapped content changed at the source.
        # "replace" (the default) retires it and commits the new values;
        # "report" leaves the stored row alone and says so. A person who has
        # categorised an imported ledger by hand wants the second.
        report_edits = str(fin.get("source_edits") or "replace") == "report"
        # What the source says about each row, for the duplicate audit
        # (imports/evidence.py). Stored beside the row, outside the
        # fingerprint, like the fill above.
        evidence_spec = fin.get("evidence") or None
        evidence_rows = 0
        evidence_failed = 0
        filled: Counter[str] = Counter()
        filled_rows = 0
        fill_skipped: Counter[str] = Counter()
        fill_rejected: Counter[str] = Counter()
        fill_failed: Counter[str] = Counter()
        unmapped_projects: Counter[str] = Counter()
        unknown_project_slugs: Counter[str] = Counter()
        edited_kept: list[str] = []
        new_merchants: set[str] = set()
        failures = RowFailures()

        for row in table.rows:
            rid = label = ""
            try:
                rid = self._row_id(row, id_col)
                ccy = (str(row.get(currency_col)) if currency_col else currency_const) or currency_const
                ccy = ccy.upper()[:3] or "SEK"
                total = _money(row.get(amount_col))
                merchant_name = ""
                if merchant_lookup:
                    merchant_name = str(self._resolve_value(
                        row, {"kind": "lookup", "lookup": merchant_lookup}, lookups, profile, aggregates) or "")
                merchant_slug = await self._resolve_merchant(
                    merchant_name, fin, merchant_cache,
                    dry_run=dry_run, new_merchants=new_merchants)
                label = merchant_name
                txn_type = type_default
                if type_lookup:
                    raw_type = str(self._resolve_value(
                        row, {"kind": "lookup", "lookup": type_lookup},
                        lookups, profile, aggregates) or "").strip()
                    # An unmapped source type falls back rather than guessing,
                    # and says so once per type — a silent default is how the
                    # axis went unnoticed in the first place.
                    if raw_type and raw_type not in type_map:
                        if raw_type not in unmapped_types:
                            unmapped_types.add(raw_type)
                            log.warning(
                                "import: no type_map entry for %r - using %r",
                                raw_type, type_default,
                            )
                    txn_type = str(type_map.get(raw_type, type_default))
                spend_kind = ""
                if spend_kind_column:
                    raw_kind = str(row.get(spend_kind_column) or "").strip()
                    # A blank is UNKNOWN, not operating. Defaulting here
                    # would file a property purchase as consumption.
                    if raw_kind:
                        if raw_kind not in spend_kind_map:
                            if raw_kind not in unmapped_kinds:
                                unmapped_kinds.add(raw_kind)
                                log.warning(
                                    "import: no spend_kind_map entry for %r", raw_kind,
                                )
                        spend_kind = str(spend_kind_map.get(raw_kind, ""))
                link_val = row.get(link_via) if link_via else None
                notes = " ".join(str(row.get(c)) for c in notes_cols if row.get(c)).strip()
                item_desc = ""
                if description_lookup:
                    item_desc = str(self._resolve_value(
                        row, {"kind": "lookup", "lookup": description_lookup}, lookups, profile, aggregates) or "")
                cat_slug = ""
                if category_lookup:
                    cat_name = str(self._resolve_value(
                        row, {"kind": "lookup", "lookup": category_lookup}, lookups, profile, aggregates) or "")
                    cat_slug = derive_slug(cat_name)
                line = LineItem(
                    item_id="", description=(item_desc or notes or "Imported transaction")[:200],
                    amount=total, category_slug=cat_slug,
                    item_code=(f"{prefix}{link_val}" if link_val not in (None, "") else ""),
                )
                label = " - ".join(p for p in (merchant_name, line.description) if p)
                tax = _money(row.get(tax_col)) if tax_col else "0.00"
                # WHEN, straight off the source column — and it has to survive
                # the same bound the HTTP edit path enforces. This truncation
                # used to be the whole check, while the row below commits at
                # status=VERIFIED: whatever the spreadsheet held became a
                # ledger date, a `transactions/YYYY-MM/` folder and a reporting
                # period, with nothing in the way. A cell holding `31/02/2026`,
                # a stray `0002-…`, or a header row lands as a real date.
                #
                # Blank it rather than dropping the row: the amount, merchant
                # and category are still worth importing, an empty date already
                # renders honestly as "(undated)", and refusing the whole row
                # would lose real data over one bad cell. The count is reported
                # so the total is never a silent lie about what arrived.
                txn_date = str(row.get(date_col) or "")[:10]
                if txn_date and txn_date_problem(txn_date):
                    undated_reasons[txn_date_problem(txn_date)] += 1
                    txn_date = ""
                txn = Transaction(
                    txn_id="", txn_date=txn_date, merchant_slug=merchant_slug,
                    # "imported" ONLY when the SOURCE named a merchant. A row
                    # that fell through to the unknown-merchant placeholder has
                    # no provenance to claim, and saying it came from the import
                    # is exactly the fabrication this axis exists to prevent.
                    merchant_source=(MERCHANT_SOURCE_IMPORTED if merchant_name else ""),
                    currency=ccy, total=total, tax=tax,
                    status=TransactionStatus.VERIFIED, items=(line,), notes=notes,
                    txn_type=txn_type,
                    spend_kind=spend_kind,
                    content_hash=hashlib.sha256(f"{profile.name}-txn-{rid}".encode()).hexdigest(),
                    source_file="data-import",
                )
                # Detect an EDITED source row by fingerprinting the mapped content.
                # The content_hash above is identity-only (stable per source row),
                # so two distinct rows never collide AND nothing migrates when this
                # code ships; the fingerprint is what tells us the VALUES changed.
                fp = _fingerprint(txn_date, merchant_slug, ccy, total, tax,
                                  line.description, line.category_slug, notes, line.item_code)
                # The fill is resolved AFTER the fingerprint and never feeds
                # it. A new row takes it at commit; a stored row takes it in
                # place — one decision (plan_fill) for both.
                fill = FillValues()
                if fill_spec:
                    fill = resolve_fill(
                        fill_spec,
                        lambda src, _row=row: self._resolve_value(
                            _row, src, lookups, profile, aggregates),
                        known_projects=known_projects,
                    )
                    if fill.unmapped_project:
                        unmapped_projects[fill.unmapped_project] += 1
                    if fill.unknown_project_slug:
                        unknown_project_slugs[fill.unknown_project_slug] += 1
                prior_txn = idmap.get("transaction", rid)
                prior_fp = idmap.get("transaction_hash", rid)
                in_place = False
                if prior_txn is None:
                    new_plan = plan_fill(txn, fill)
                    for name in new_plan.rejected:
                        fill_rejected[name] += 1
                    txn = apply_plan_to_new(txn, new_plan)
                    txn_id = "" if dry_run else await self._ledger.commit_transaction(txn)
                    committed += 1
                elif prior_fp is None:
                    # First re-import after edit-detection shipped: the prior import
                    # has no recorded fingerprint. Adopt it (record the fp) without
                    # churning the ledger -- re-archiving every historical row would
                    # be far more harmful than the one-time miss of a pre-upgrade edit
                    # (which self-heals on its next change).
                    txn_id = prior_txn
                    adopted += 1
                    in_place = True
                elif prior_fp == fp:
                    txn_id = prior_txn  # unchanged -- skip the ledger entirely
                    unchanged += 1
                    in_place = True
                    # ...except the money-flow type, which is reconciled IN
                    # PLACE. txn_type is deliberately NOT part of the
                    # fingerprint: adding it would make every pre-existing row
                    # look edited, and the edited path retires the row and
                    # re-commits it from the source -- destroying every
                    # category and project the user has assigned since the
                    # import. A one-column update is the only safe way to let
                    # a type mapping reach rows that already exist.
                    if type_lookup and await self._reconcile_txn_type(
                        prior_txn, txn_type, dry_run=dry_run,
                    ):
                        retyped += 1
                    if spend_kind_column and await self._reconcile_spend_kind(
                        prior_txn, spend_kind, dry_run=dry_run,
                    ):
                        rekinded += 1
                elif report_edits:
                    # The source row changed, and this profile says a stored
                    # row is not replaced for that. Leave it — and leave its
                    # recorded fingerprint, so the difference keeps being
                    # reported until someone decides what to do about it.
                    txn_id = prior_txn
                    fp = prior_fp
                    edited_kept.append(str(rid))
                    in_place = True
                else:
                    # Edited at the source: retire the stale txn (soft-delete keeps the
                    # audit trail) and commit the corrected one. Without a retire path
                    # the identity content_hash would dedup back to the stale row, so
                    # degrade visibly rather than silently re-importing the old values.
                    txn = apply_plan_to_new(txn, plan_fill(txn, fill))
                    if dry_run:
                        txn_id = prior_txn
                    elif can_retire:
                        await self._ledger.soft_delete_transaction(prior_txn)
                        txn_id = await self._ledger.commit_transaction(txn)
                    else:
                        txn_id = await self._ledger.commit_transaction(txn)
                    updated += 1
                if in_place and fill_spec:
                    plan = await self._fill_in_place(prior_txn, fill, dry_run=dry_run)
                    if plan is not None:
                        if plan.skipped:
                            fill_skipped[plan.skipped] += 1
                        for name in plan.rejected:
                            fill_rejected[name] += 1
                        for name in plan.fields:
                            filled[name] += 1
                        for name in plan.failed:
                            fill_failed[name] += 1
                        if plan.fields:
                            filled_rows += 1
                if evidence_spec:
                    resolve = lambda src, _row=row: self._resolve_value(  # noqa: E731
                        _row, src, lookups, profile, aggregates)
                    if dry_run:
                        evidence_rows += 1
                    elif txn_id and hasattr(self._ledger, "set_source_evidence"):
                        if await self._ledger.set_source_evidence(
                            txn_id,
                            source_kind=str(evidence_spec.get("source_kind") or ""),
                            entered_at=evidence_text(resolve(evidence_spec.get("entered_at"))),
                            source_record=str(rid),
                            source_item=evidence_text(resolve(evidence_spec.get("source_item"))),
                        ):
                            evidence_rows += 1
                        else:
                            evidence_failed += 1
                if not dry_run:
                    idmap.put("transaction", rid, txn_id)
                    idmap.put("transaction_hash", rid, fp)
            except Exception as exc:  # noqa: BLE001
                failed += 1
                log.warning("import: finance row failed", exc_info=True)
                failures.add(rid, label, exc)
        if undated_reasons:
            log.warning(
                "import: %d row(s) imported without a date — unusable source "
                "values by reason: %s",
                sum(undated_reasons.values()),
                dict(undated_reasons),
            )
        summary: dict[str, Any] = {
            "committed": committed, "updated": updated, "unchanged": unchanged,
            "adopted": adopted, "failed": failed, "retyped": retyped,
            "rekinded": rekinded,
            "merchants": len(merchant_cache),
            "unmapped_types": sorted(unmapped_types),
            "unmapped_spend_kinds": sorted(unmapped_kinds),
            "unusable_dates": sum(undated_reasons.values()),
            "unusable_date_reasons": dict(undated_reasons),
        }
        failures.into(summary)
        if dry_run:
            summary["dry_run"] = True
            # Merchants an apply would CREATE. On a re-run of an import that
            # already ran this should be 0; anything else means a merchant
            # was renamed or merged since, and the rows behind it would be
            # treated as edited.
            summary["new_merchants"] = sorted(new_merchants)
        if fill_spec:
            # Counts are stored rows per field, true and uncapped. On a dry
            # run they are what an apply WOULD complete; on an apply, what
            # the ledger confirmed it wrote.
            summary["fill"] = {
                "rows": filled_rows,
                "fields": {name: filled[name] for name in FILL_FIELDS if filled[name]},
                "skipped": dict(fill_skipped),
                "rejected": dict(fill_rejected),
                "failed": dict(fill_failed),
                "unmapped_projects": dict(unmapped_projects.most_common()),
                "unknown_project_slugs": dict(unknown_project_slugs.most_common()),
            }
        if evidence_spec:
            # Rows whose source evidence was recorded (on a dry run: would
            # be), and rows the ledger refused, so a count of recorded rows
            # is never a count of attempts.
            summary["evidence"] = {
                "source_kind": str(evidence_spec.get("source_kind") or ""),
                "rows": evidence_rows,
                "failed": evidence_failed,
            }
        if report_edits:
            # Source rows that differ from what is stored and were left
            # alone. The count is exact; the ids are a sample for looking.
            summary["edited_kept"] = len(edited_kept)
            summary["edited_kept_sample"] = edited_kept[:25]
        return summary

    def _known_project_slugs(self) -> set[str] | None:
        """Slugs of the projects that exist, or ``None`` when that cannot be
        read — in which case a mapped slug is written as mapped."""
        if self._projects is None or not hasattr(self._projects, "list_projects"):
            return None
        try:
            return {
                str(p.get("slug") or "") for p in self._projects.list_projects()
                if isinstance(p, dict) and p.get("slug")
            }
        except Exception:  # noqa: BLE001 - validation is a courtesy, not a gate
            log.warning("import: could not list projects to validate the fill map", exc_info=True)
            return None

    async def _fill_in_place(self, txn_id: str, fill: FillValues,
                             *, dry_run: bool) -> FillPlan | None:
        """Complete one stored row from ``fill`` — blank fields only.

        Reads the row, lets ``plan_fill`` decide, then writes each planned
        field through the ledger's own in-place methods. A field the ledger
        refuses moves from ``fields`` to ``failed``, so the caller's counts
        are of rows actually completed. Returns ``None`` when the row
        cannot be read (or this ledger cannot be read from at all).
        """
        ledger = self._ledger
        if not hasattr(ledger, "get_transaction"):
            return None
        try:
            existing = await ledger.get_transaction(txn_id)
        except Exception:  # noqa: BLE001 - one bad row never kills the batch
            log.debug("import: could not read %s to complete it", txn_id)
            return None
        if existing is None:
            return None
        plan = plan_fill(existing, fill)
        if dry_run or not plan.fields:
            return plan

        done: list[str] = []

        async def write(names: list[str], call: Any) -> None:
            try:
                ok = bool(await call)
            except Exception:  # noqa: BLE001
                log.warning("import: fill failed for %s (%s)", txn_id, names, exc_info=True)
                ok = False
            (done if ok else plan.failed).extend(names)

        items = tuple(getattr(existing, "items", ()) or ())
        item_id = getattr(items[0], "item_id", "") if len(items) == 1 else ""
        if plan.line or plan.total is not None:
            names = [n for n in ("quantity", "unit_price", "tax_rate", "amount") if n in plan.fields]
            if hasattr(ledger, "patch_amount_fields"):
                await write(names, ledger.patch_amount_fields(
                    txn_id, total=plan.total, item_id=item_id or None, **plan.line))
            else:
                plan.failed.extend(names)
        if plan.tax is not None:
            if hasattr(ledger, "patch_vat_fields"):
                await write(["tax"], ledger.patch_vat_fields(txn_id, tax=plan.tax))
            else:
                plan.failed.append("tax")
        if plan.line_project is not None:
            slug, stamp = plan.line_project
            if item_id and hasattr(ledger, "update_line_item"):
                await write(["project"], ledger.update_line_item(
                    item_id, project_slug=slug, project_source=stamp))
            else:
                plan.failed.append("project")
        if plan.date is not None or plan.notes is not None:
            names = [n for n in ("date", "notes") if n in plan.fields]
            await write(names, ledger.update_transaction_meta(
                txn_id, txn_date=plan.date, notes=plan.notes))
        plan.fields = [n for n in plan.fields if n in done]
        if plan.fields:
            await self._remirror(txn_id, old_date=str(getattr(existing, "txn_date", "") or ""),
                                 date_changed="date" in plan.fields)
        return plan

    async def _remirror(self, txn_id: str, *, old_date: str, date_changed: bool) -> None:
        """Re-write a completed row's markdown mirror from the ledger row.

        The SQLite row is the truth and the markdown its materialized export
        (Requirement 1): a row completed in the database and not on disk
        would leave Obsidian, grep and backups reading the old record.
        Verified rows only — that is the tree ``write_transaction`` owns.
        Never raises: a stale file is not lost data, and is logged.
        """
        if self._writer is None:
            return
        try:
            import asyncio

            from agntspace.finance.storage import (
                remove_transaction_markdown,
                transaction_path,
                write_transaction,
            )

            fresh = await self._ledger.get_transaction(txn_id)
            status = getattr(fresh, "status", "")
            if fresh is None or str(getattr(status, "value", status)) != "verified":
                return
            await asyncio.to_thread(write_transaction, self._writer, fresh)
            # A row that gained its date moves to that month's folder. The
            # undated mirror was filed under the month it was first written,
            # which nothing records — so find it by id instead of by date.
            if date_changed and self._paths is not None:
                keep = transaction_path(txn_id, fresh.txn_date)
                if old_date and transaction_path(txn_id, old_date) != keep:
                    remove_transaction_markdown(self._paths, txn_id=txn_id, txn_date=old_date)
                elif not old_date:
                    await asyncio.to_thread(self._drop_stale_mirrors, txn_id, keep)
        except Exception:  # noqa: BLE001
            log.exception("import: markdown re-mirror failed for %s", txn_id)

    def _drop_stale_mirrors(self, txn_id: str, keep_logical: str) -> None:
        """Remove ``transactions/<month>/<txn_id>.md`` files other than the
        one at ``keep_logical``. Confined to the transactions tree."""
        root = Path(self._paths.resolve("finance/transactions"))
        keep = Path(self._paths.resolve(keep_logical)).resolve()
        if not root.is_dir():
            return
        for found in root.glob(f"*/{txn_id}.md"):
            if found.resolve() != keep:
                try:
                    found.unlink()
                except OSError:
                    log.warning("import: could not remove stale mirror %s", found)

    async def _reconcile_txn_type(self, txn_id: str, txn_type: str,
                                  *, dry_run: bool = False) -> bool:
        """Set an existing row's money-flow type when it disagrees. Returns
        True iff a row actually changed, so the caller's count is real.

        Reads before writing so an unchanged type is not reported as work,
        and so a re-run is a genuine no-op rather than a no-op that inflates
        its own summary (Rule 20 - the number has to be measured).
        """
        try:
            existing = await self._ledger.get_transaction(txn_id)
        except Exception:  # noqa: BLE001 - one bad row never kills the batch
            log.debug("import: could not read %s to reconcile type", txn_id)
            return False
        if existing is None:
            return False
        if (getattr(existing, "txn_type", "") or "") == txn_type:
            return False
        if dry_run:
            return True
        try:
            return bool(await self._ledger.update_transaction_meta(
                txn_id, txn_type=txn_type,
            ))
        except Exception:  # noqa: BLE001
            log.warning("import: type reconcile failed for %s", txn_id, exc_info=True)
            return False

    async def _reconcile_spend_kind(self, txn_id: str, spend_kind: str,
                                    *, dry_run: bool = False) -> bool:
        """Set an existing row's capital/operating kind when it disagrees.

        Same in-place contract as ``_reconcile_txn_type`` and for the same
        reason: this must never travel through the retire-and-recommit path,
        which would discard the categories and projects the user has
        assigned since the import.
        """
        if not spend_kind:
            return False  # unknown never overwrites a value someone set
        try:
            existing = await self._ledger.get_transaction(txn_id)
        except Exception:  # noqa: BLE001 - one bad row never kills the batch
            log.debug("import: could not read %s to reconcile spend_kind", txn_id)
            return False
        if existing is None:
            return False
        if (getattr(existing, "spend_kind", "") or "") == spend_kind:
            return False
        if dry_run:
            return True
        try:
            return bool(await self._ledger.update_transaction_meta(
                txn_id, spend_kind=spend_kind,
            ))
        except Exception:  # noqa: BLE001
            log.warning("import: spend_kind reconcile failed for %s", txn_id, exc_info=True)
            return False

    async def _resolve_merchant(self, name: str, fin: dict[str, Any],
                                cache: dict[str, str], *, dry_run: bool = False,
                                new_merchants: set[str] | None = None) -> str:
        key = name or "__unknown__"
        if key in cache:
            return cache[key]
        if self._merchants is None:
            slug = fin.get("unknown_merchant_slug", "import-unknown-merchant")
            cache[key] = slug
            return slug
        if dry_run:
            # A preview creates nothing. Ask which slug the write WOULD use
            # (one derivation, shared with upsert_merchant) and note the
            # merchants that do not exist yet.
            unknown = fin.get("unknown_merchant_slug", "import-unknown-merchant")
            if hasattr(self._merchants, "peek_merchant"):
                slug, exists = await self._merchants.peek_merchant(
                    slug="" if name else unknown,
                    canonical_name=name or fin.get("unknown_merchant_name", "Unknown (import)"))
            else:
                slug, exists = (derive_slug(name) if name else unknown), True
            if not exists and new_merchants is not None:
                new_merchants.add(name or unknown)
            cache[key] = slug
            return slug
        if name:
            slug = await self._merchants.upsert_merchant(canonical_name=name)
        else:
            slug = await self._merchants.upsert_merchant(
                slug=fin.get("unknown_merchant_slug", "import-unknown-merchant"),
                canonical_name=fin.get("unknown_merchant_name", "Unknown (import)"))
        cache[key] = slug
        return slug

    # ── tasks ──

    def _apply_tasks(self, dataset: RawDataset, idmap: IdMap, profile: Profile) -> dict[str, Any]:
        tasks = profile.tasks or {}
        table = dataset.table(tasks.get("table", ""))
        if table is None or self._tasks is None or not hasattr(self._tasks, "create_task"):
            return {"created": 0, "skipped": "no table/task service"}
        id_col = tasks.get("id_column")
        title_col = tasks.get("title_column", "")
        brief_col = tasks.get("brief_column")
        flt = tasks.get("filter", {})
        project_slug = tasks.get("project_slug", "imported-tasks")
        if self._projects is not None and hasattr(self._projects, "create_project"):
            try:
                self._projects.create_project(tasks.get("project_name", "Imported tasks"))
            except Exception:  # noqa: BLE001
                pass
        created = failed = 0
        failures = RowFailures()
        for row in table.rows:
            if not all(str(row.get(k)) == str(v) for k, v in flt.items()):
                continue
            rid = self._row_id(row, id_col)
            if idmap.has("task", rid):
                continue
            title = str(row.get(title_col) or f"Imported task {rid}")[:120]
            brief = str(row.get(brief_col) or "") if brief_col else ""
            try:
                path = self._tasks.create_task(title=title, brief=brief, project=project_slug,
                                               domain="general")
                idmap.put("task", rid, str(path))
                created += 1
            except Exception as exc:  # noqa: BLE001
                failed += 1
                log.warning("import: task row failed", exc_info=True)
                failures.add(rid, title, exc)
        return failures.into({"created": created, "failed": failed, "project": project_slug})
