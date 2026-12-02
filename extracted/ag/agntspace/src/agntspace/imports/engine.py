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
                    tables.append({"table": prof.collection["table"], "slug": c.get("collection_slug"),
                                   "created": c.get("created", 0), "updated": c.get("updated", 0),
                                   "failed": c.get("failed", 0)})
                except Exception:  # noqa: BLE001 — one bad table never kills the run
                    log.warning("auto-import: table %s failed", prof.collection.get("table"),
                                exc_info=True)
                    tables.append({"table": prof.collection["table"], "slug": None,
                                   "created": 0, "updated": 0, "failed": -1})
            return {
                "ok": True, "mode": "auto_all", "tables": tables,
                "total_tables": len(tables),
                "created": sum(t["created"] for t in tables),
                "updated": sum(t["updated"] for t in tables),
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
                summary["collection"] = self._apply_collection(
                    dataset, profile, lookups, aggregates, idmap, active)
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
                          active: dict[str, bool]) -> dict[str, Any]:
        coll = profile.collection
        slug = coll.get("slug") or derive_slug(coll.get("name", "imported"))
        table = dataset.table(coll.get("table", ""))
        if table is None:
            return {"created": 0, "updated": 0, "failed": 0, "skipped": "table missing"}

        want_coll = active.get("collection", True)
        want_graph = active.get("graph", False) and self._graph is not None
        props = self._build_properties(table, profile, lookups, aggregates)
        # property key → source spec (declared + inferred), for per-row value resolution
        src_by_key = {p["key"]: p.get("source") for p in props if p.get("source")}
        for raw in coll.get("properties", []):
            src_by_key[raw["key"]] = raw.get("source")
        prop_types = {p["key"]: p["type"] for p in props}

        if want_coll and self._collections is not None:
            schema_props = [{k: v for k, v in p.items() if k != "source"} for p in props]
            try:
                self._collections.get_collection(slug)
                self._collections.update_collection(slug, properties=schema_props)
            except KeyError:
                self._collections.create_collection(
                    coll.get("name", slug), description=coll.get("description", ""),
                    properties=schema_props,
                )

        id_col = coll.get("id_column")
        title_cols = coll.get("title_columns", [])
        body_col = coll.get("body_column")
        ginst = (profile.graph or {}).get("instances") if want_graph else None
        created = updated = failed = gtri = 0

        for row in table.rows:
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
                    if existing:
                        self._collections.update_item(slug, existing, title=title, values=values, body=body)
                        updated += 1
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
            except Exception:  # noqa: BLE001 — one bad row never kills the batch
                failed += 1
                log.warning("import: collection row failed", exc_info=True)

        return {"collection_slug": slug, "created": created, "updated": updated,
                "failed": failed, "graph_triples": gtri}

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

    async def _apply_finance(self, dataset: RawDataset, profile: Profile,
                             lookups: LookupEngine, aggregates: AggregateEngine,
                             idmap: IdMap) -> dict[str, Any]:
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

        for row in table.rows:
            try:
                rid = self._row_id(row, id_col)
                ccy = (str(row.get(currency_col)) if currency_col else currency_const) or currency_const
                ccy = ccy.upper()[:3] or "SEK"
                total = _money(row.get(amount_col))
                merchant_name = ""
                if merchant_lookup:
                    merchant_name = str(self._resolve_value(
                        row, {"kind": "lookup", "lookup": merchant_lookup}, lookups, profile, aggregates) or "")
                merchant_slug = await self._resolve_merchant(merchant_name, fin, merchant_cache)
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
                prior_txn = idmap.get("transaction", rid)
                prior_fp = idmap.get("transaction_hash", rid)
                if prior_txn is None:
                    txn_id = await self._ledger.commit_transaction(txn)
                    committed += 1
                elif prior_fp is None:
                    # First re-import after edit-detection shipped: the prior import
                    # has no recorded fingerprint. Adopt it (record the fp) without
                    # churning the ledger -- re-archiving every historical row would
                    # be far more harmful than the one-time miss of a pre-upgrade edit
                    # (which self-heals on its next change).
                    txn_id = prior_txn
                    adopted += 1
                elif prior_fp == fp:
                    txn_id = prior_txn  # unchanged -- skip the ledger entirely
                    unchanged += 1
                    # ...except the money-flow type, which is reconciled IN
                    # PLACE. txn_type is deliberately NOT part of the
                    # fingerprint: adding it would make every pre-existing row
                    # look edited, and the edited path retires the row and
                    # re-commits it from the source -- destroying every
                    # category and project the user has assigned since the
                    # import. A one-column update is the only safe way to let
                    # a type mapping reach rows that already exist.
                    if type_lookup and await self._reconcile_txn_type(
                        prior_txn, txn_type,
                    ):
                        retyped += 1
                    if spend_kind_column and await self._reconcile_spend_kind(
                        prior_txn, spend_kind,
                    ):
                        rekinded += 1
                else:
                    # Edited at the source: retire the stale txn (soft-delete keeps the
                    # audit trail) and commit the corrected one. Without a retire path
                    # the identity content_hash would dedup back to the stale row, so
                    # degrade visibly rather than silently re-importing the old values.
                    if can_retire:
                        await self._ledger.soft_delete_transaction(prior_txn)
                        txn_id = await self._ledger.commit_transaction(txn)
                    else:
                        txn_id = await self._ledger.commit_transaction(txn)
                    updated += 1
                idmap.put("transaction", rid, txn_id)
                idmap.put("transaction_hash", rid, fp)
            except Exception:  # noqa: BLE001
                failed += 1
                log.warning("import: finance row failed", exc_info=True)
        if undated_reasons:
            log.warning(
                "import: %d row(s) imported without a date — unusable source "
                "values by reason: %s",
                sum(undated_reasons.values()),
                dict(undated_reasons),
            )
        return {"committed": committed, "updated": updated, "unchanged": unchanged,
                "adopted": adopted, "failed": failed, "retyped": retyped,
                "rekinded": rekinded,
                "merchants": len(merchant_cache),
                "unmapped_types": sorted(unmapped_types),
                "unmapped_spend_kinds": sorted(unmapped_kinds),
                "unusable_dates": sum(undated_reasons.values()),
                "unusable_date_reasons": dict(undated_reasons)}

    async def _reconcile_txn_type(self, txn_id: str, txn_type: str) -> bool:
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
        try:
            return bool(await self._ledger.update_transaction_meta(
                txn_id, txn_type=txn_type,
            ))
        except Exception:  # noqa: BLE001
            log.warning("import: type reconcile failed for %s", txn_id, exc_info=True)
            return False

    async def _reconcile_spend_kind(self, txn_id: str, spend_kind: str) -> bool:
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
        try:
            return bool(await self._ledger.update_transaction_meta(
                txn_id, spend_kind=spend_kind,
            ))
        except Exception:  # noqa: BLE001
            log.warning("import: spend_kind reconcile failed for %s", txn_id, exc_info=True)
            return False

    async def _resolve_merchant(self, name: str, fin: dict[str, Any],
                                cache: dict[str, str]) -> str:
        key = name or "__unknown__"
        if key in cache:
            return cache[key]
        if self._merchants is None:
            slug = fin.get("unknown_merchant_slug", "import-unknown-merchant")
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
            except Exception:  # noqa: BLE001
                failed += 1
                log.warning("import: task row failed", exc_info=True)
        return {"created": created, "failed": failed, "project": project_slug}
