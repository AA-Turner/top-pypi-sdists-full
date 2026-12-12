"""Import profile — the declarative mapping the visual mapper produces.

A profile says how a ``RawDataset``'s tables/columns map onto AgntSpace
targets. It is plain data (YAML/JSON), never code — the guided UI emits it,
and it can be hand-written or saved/reloaded for re-syncable imports.

Sections (all optional except ``collection``):

    name: my-import
    source: {type: csv|xlsx|sqlite|access, path: "...", table: "..."}
    collection:
      slug, name, description, table, id_column, title_columns: [...],
      body_column, infer_unmapped: true,
      properties: [{key, name, type, source: {kind, column|lookup|const}, options_from, extra_options}]
    lookups: {<name>: [{via, table, key, take}, ...]}    # FK join chains
    aggregates: {<name>: {from, via_lookup|via_column, equals_source, reduce,
                          value, filter, decimals, format, separator, distinct}}
    graph:
      taxonomy: [{table, id_column, name_column, parent_table, parent_fk, predicate, entity_type}]
      instances: {entity_type, edges: [{predicate, object: {kind, column|lookup}, object_type}]}
    finance: {table, id_column, date_column, amount_column, currency_column, currency_const,
              tax_column, merchant_lookup, link_via, notes_columns: [...],
              fill: {quantity, unit_price, tax, tax_rate, amount, date, project, notes},
              source_edits: replace|report}

``finance.fill`` completes rows IN PLACE (blank fields only) and is never part
of the change fingerprint — see :mod:`agntspace.imports.fill`. The columns
listed before it DO feed the fingerprint: adding one of those to a profile
that has already been imported makes every stored row look edited.
``source_edits: report`` leaves a stored row alone when its source row
changed, and reports it, instead of retiring and re-committing it.
    tasks: {table, id_column, title_column, brief_column, filter: {col: val}, project_slug, project_name}
    scopes: {collection, graph, finance, tasks}

The engine reads sections as plain dicts (Rule 12: the profile IS user
config). This module owns the typed wrapper, validation, YAML round-trip, and
the :class:`LookupEngine` that resolves the join chains.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from agntspace.imports.adapters.base import RawDataset

log = logging.getLogger(__name__)

__all__ = [
    "AggregateEngine",
    "LookupEngine",
    "Profile",
    "ProfileError",
    "auto_profile",
    "auto_profiles",
]

_DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


class ProfileError(ValueError):
    """A profile is structurally invalid."""


@dataclass(slots=True)
class Profile:
    name: str = "import"
    source: dict[str, Any] = field(default_factory=dict)
    collection: dict[str, Any] = field(default_factory=dict)
    lookups: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    aggregates: dict[str, dict[str, Any]] = field(default_factory=dict)
    graph: dict[str, Any] | None = None
    finance: dict[str, Any] | None = None
    tasks: dict[str, Any] | None = None
    scopes: dict[str, bool] = field(default_factory=dict)

    # ── round-trip ──

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "name": self.name,
            "source": self.source,
            "collection": self.collection,
            "lookups": self.lookups,
            "scopes": self.scopes,
        }
        if self.aggregates:
            out["aggregates"] = self.aggregates
        if self.graph is not None:
            out["graph"] = self.graph
        if self.finance is not None:
            out["finance"] = self.finance
        if self.tasks is not None:
            out["tasks"] = self.tasks
        return out

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Profile:
        if not isinstance(raw, dict):
            raise ProfileError("profile must be a mapping")
        return cls(
            name=str(raw.get("name") or "import"),
            source=dict(raw.get("source") or {}),
            collection=dict(raw.get("collection") or {}),
            lookups={k: list(v) for k, v in (raw.get("lookups") or {}).items()},
            aggregates={k: dict(v) for k, v in (raw.get("aggregates") or {}).items()},
            graph=raw.get("graph"),
            finance=raw.get("finance"),
            tasks=raw.get("tasks"),
            scopes=dict(raw.get("scopes") or {}),
        )

    def to_yaml(self) -> str:
        return yaml.safe_dump(self.to_dict(), sort_keys=False, allow_unicode=True)

    @classmethod
    def from_yaml(cls, text: str) -> Profile:
        data = yaml.safe_load(text)
        if not isinstance(data, dict):
            raise ProfileError("profile YAML is not a mapping")
        return cls.from_dict(data)

    # ── validation ──

    def validate(self, dataset: RawDataset | None = None) -> list[str]:
        """Return a list of human-readable problems ([] when valid).

        Structural checks always run; when a dataset is supplied, table/column
        references are checked against it too.
        """
        problems: list[str] = []
        coll = self.collection
        if not coll.get("table"):
            problems.append("collection.table is required")
        if not coll.get("title_columns"):
            problems.append("collection.title_columns must list at least one column")
        fin = self.finance or {}
        if fin.get("fill") is not None:
            from agntspace.imports.fill import validate_fill

            fin_table = dataset.table(fin.get("table") or "") if dataset is not None else None
            problems.extend(validate_fill(
                fin.get("fill"), self.lookups, aggregates=self.aggregates,
                columns=set(fin_table.column_names()) if fin_table is not None else None))
        if fin.get("evidence") is not None:
            from agntspace.imports.evidence import validate_evidence

            fin_table = dataset.table(fin.get("table") or "") if dataset is not None else None
            problems.extend(validate_evidence(
                fin.get("evidence"), self.lookups, aggregates=self.aggregates,
                columns=set(fin_table.column_names()) if fin_table is not None else None))
        if fin.get("source_edits") not in (None, "", "replace", "report"):
            problems.append("finance.source_edits must be 'replace' or 'report'")
        if dataset is not None:
            self._validate_refs(dataset, problems)
        return problems

    def _validate_refs(self, dataset: RawDataset, problems: list[str]) -> None:
        def cols(table: str) -> set[str]:
            t = dataset.table(table)
            return set(t.column_names()) if t else set()

        ctable = self.collection.get("table")
        if ctable and dataset.table(ctable) is None:
            problems.append(f"collection.table {ctable!r} not found in source")
        else:
            available = cols(ctable) if ctable else set()
            for c in self.collection.get("title_columns", []):
                if c not in available:
                    problems.append(f"collection.title_columns: {c!r} not in {ctable!r}")
            idc = self.collection.get("id_column")
            if idc and idc not in available:
                problems.append(f"collection.id_column {idc!r} not in {ctable!r}")
        for name, hops in self.lookups.items():
            for i, hop in enumerate(hops):
                tbl = hop.get("table")
                if tbl and dataset.table(tbl) is None:
                    problems.append(f"lookup {name!r} hop {i}: table {tbl!r} not found")
        for name, spec in self.aggregates.items():
            ftable = spec.get("from")
            if not ftable:
                problems.append(f"aggregate {name!r}: 'from' table is required")
            elif dataset.table(ftable) is None:
                problems.append(f"aggregate {name!r}: from-table {ftable!r} not found")
            if not spec.get("via_lookup") and not spec.get("via_column"):
                problems.append(f"aggregate {name!r}: needs 'via_lookup' or 'via_column'")
            if spec.get("via_lookup") and spec["via_lookup"] not in self.lookups:
                problems.append(f"aggregate {name!r}: via_lookup {spec['via_lookup']!r} undefined")
            if not spec.get("equals_source"):
                problems.append(f"aggregate {name!r}: 'equals_source' is required")
            op = spec.get("reduce", "count")
            if op != "count" and not spec.get("value") and not spec.get("value_lookup"):
                problems.append(
                    f"aggregate {name!r}: reduce {op!r} needs a 'value' column or a 'value_lookup'")
            if spec.get("value_lookup") and spec["value_lookup"] not in self.lookups:
                problems.append(
                    f"aggregate {name!r}: value_lookup {spec['value_lookup']!r} undefined")


class LookupEngine:
    """Resolves named FK join chains against a RawDataset.

    A lookup is a list of hops ``[{via, table, key, take}, ...]``. Starting
    from a source row, each hop reads ``via`` from the current context row,
    finds the row in ``table`` whose ``key`` equals it, and makes that the new
    context. The final value is the last hop's ``take`` column. Table indexes
    are built once and cached.
    """

    def __init__(self, dataset: RawDataset) -> None:
        self._dataset = dataset
        self._indexes: dict[tuple[str, str], dict[Any, dict[str, Any]]] = {}

    def _index(self, table: str, key: str) -> dict[Any, dict[str, Any]]:
        cache_key = (table, key)
        if cache_key not in self._indexes:
            t = self._dataset.table(table)
            self._indexes[cache_key] = t.index_by(key) if t else {}
        return self._indexes[cache_key]

    def resolve(self, source_row: dict[str, Any], hops: list[dict[str, Any]]) -> Any:
        if not hops:
            return ""
        ctx: dict[str, Any] | None = source_row
        for hop in hops:
            if ctx is None:
                return ""
            fk = ctx.get(hop.get("via", ""))
            if fk is None or fk == "":
                return ""
            ctx = self._index(hop.get("table", ""), hop.get("key", "")).get(fk)
        if ctx is None:
            return ""
        return ctx.get(hops[-1].get("take", ""), "")


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        # tolerate locale-ish strings ("1 234,50", "1,234.50") best-effort
        s = str(value).strip().replace(" ", "").replace(" ", "")
        if "," in s and "." in s:
            s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
        elif "," in s:
            s = s.replace(",", ".")
        try:
            return float(s)
        except (TypeError, ValueError):
            return None


def _agg_key(value: Any) -> str:
    """Normalize a join key to a string so an int FK on one side matches a
    text FK on the other (CSV gives strings, Access gives ints for the same id)."""
    return "" if value is None else str(value).strip()


class AggregateEngine:
    """Resolves reverse multi-row reductions — the join the LookupEngine can't do.

    A LookupEngine walks FORWARD from a row down an FK chain and takes one
    value. An aggregate goes the other way: it gathers every row in a *child*
    table that points BACK at the current source row, then reduces them
    (``sum`` / ``count`` / ``min`` / ``max`` / ``avg`` / ``first`` / ``last`` /
    ``concat``). This is what turns "the transactions for this belonging" into
    "total spend / times bought / acquired date" on the belonging itself.

    A spec is plain profile data::

        from: t_Transaction          # child table to scan
        via_lookup: txn_to_instance  # lookup applied to a CHILD row → source key
        # ...or, for a direct single-column FK on the child:
        via_column: AID_Item_Instance
        equals_source: AID_Item_Instance   # source-row column the key must equal
        reduce: sum                  # sum|count|min|max|avg|first|last|concat
        value: Price_Paid_SEK        # child column to reduce (ignored for count)
        value_lookup: txn_merchant   # ...or a lookup applied to each child row,
                                     # for a value that lives a join away
        filter: {Void: "False"}      # optional: keep only matching child rows
        decimals: 2                  # optional: round sum/avg
        format: date                 # optional: trim a result to YYYY-MM-DD
        format: hyperlink            # ...or read an Access hyperlink cell
                                     # (display#address#) as plain text
        separator: ", "              # optional: concat join (default ", ")
        distinct: true               # optional: concat dedupes
        exclude: ["_Unspecified"]    # optional: values that stand for "none"
                                     # in the source and are not reduced

    Child rows are bucketed by source key once per aggregate (one pass over the
    child table), so per-source-row resolution is O(bucket size).
    """

    def __init__(self, dataset: RawDataset, lookups: LookupEngine, profile: Profile) -> None:
        self._dataset = dataset
        self._lookups = lookups
        self._profile = profile
        self._buckets: dict[str, dict[str, list[dict[str, Any]]]] = {}

    def _bucket(self, name: str, spec: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        if name in self._buckets:
            return self._buckets[name]
        buckets: dict[str, list[dict[str, Any]]] = {}
        child = self._dataset.table(spec.get("from", ""))
        if child is not None:
            via_lookup = spec.get("via_lookup")
            via_column = spec.get("via_column")
            hops = self._profile.lookups.get(via_lookup, []) if via_lookup else None
            for crow in child.rows:
                if hops is not None:
                    raw_key = self._lookups.resolve(crow, hops)
                else:
                    raw_key = crow.get(via_column, "")
                key = _agg_key(raw_key)
                if key:
                    buckets.setdefault(key, []).append(crow)
        self._buckets[name] = buckets
        return buckets

    def resolve(self, source_row: dict[str, Any], name: str) -> Any:
        spec = self._profile.aggregates.get(name)
        if not spec:
            return ""
        buckets = self._bucket(name, spec)
        rows = buckets.get(_agg_key(source_row.get(spec.get("equals_source", ""))), [])
        flt = spec.get("filter")
        if flt:
            rows = [r for r in rows if all(str(r.get(k)) == str(v) for k, v in flt.items())]
        # ``value_lookup`` reduces a value that lives a join away from the
        # child row (the merchant NAME behind a transaction's organisation
        # id) — the child column itself would only yield the foreign key.
        value_lookup = spec.get("value_lookup")
        if value_lookup and spec.get("reduce", "count") != "count":
            hops = self._profile.lookups.get(value_lookup, [])
            return self._reduce(spec, rows, [self._lookups.resolve(r, hops) for r in rows])
        return self._reduce(spec, rows)

    @staticmethod
    def _reduce(spec: dict[str, Any], rows: list[dict[str, Any]],
                values: list[Any] | None = None) -> Any:
        op = spec.get("reduce", "count")
        if op == "count":
            return len(rows)
        value_col = spec.get("value", "")
        raw = values if values is not None else [r.get(value_col) for r in rows]
        # A source's own word for "nothing here" (a placeholder supplier, a
        # dash) is not a value: reduced like one, it becomes every item's
        # merchant.
        exclude = {str(x).strip() for x in spec.get("exclude") or []}
        present = [v for v in raw
                   if v is not None and str(v).strip() != "" and str(v).strip() not in exclude]
        if op in ("sum", "avg"):
            nums = [n for n in (_to_float(v) for v in present) if n is not None]
            if not nums:
                return 0 if op == "sum" else ""
            total = sum(nums) if op == "sum" else sum(nums) / len(nums)
            decimals = spec.get("decimals")
            return round(total, int(decimals)) if decimals is not None else total
        if op in ("min", "max"):
            if not present:
                return ""
            nums = [_to_float(v) for v in present]
            if all(n is not None for n in nums):
                chosen: Any = max(nums) if op == "max" else min(nums)  # type: ignore[type-var]
                decimals = spec.get("decimals")
                return round(chosen, int(decimals)) if decimals is not None else chosen
            strs = [str(v) for v in present]
            chosen = max(strs) if op == "max" else min(strs)
            return AggregateEngine._maybe_date(chosen, spec)
        if op == "first":
            return AggregateEngine._maybe_date(present[0], spec) if present else ""
        if op == "last":
            return AggregateEngine._maybe_date(present[-1], spec) if present else ""
        if op == "concat":
            sep = spec.get("separator", ", ")
            parts = [str(AggregateEngine._maybe_date(v, spec)).strip() for v in present]
            parts = [p for p in parts if p]
            if spec.get("distinct"):
                seen: set[str] = set()
                parts = [p for p in parts if not (p in seen or seen.add(p))]
            return sep.join(parts)
        return ""

    @staticmethod
    def _maybe_date(value: Any, spec: dict[str, Any]) -> Any:
        if spec.get("format") == "hyperlink":
            from agntspace.imports.fill import hyperlink_text

            return hyperlink_text(value)
        if spec.get("format") == "date":
            m = _DATE_PREFIX_RE.match(str(value))
            if m:
                return m.group(1)
        return value


_ID_RE = re.compile(r"^(aid_|id_|.*_id$|id)$", re.IGNORECASE)


def _detect_id_column(table) -> str | None:  # noqa: ANN001
    """Pick a stable primary-key column for idempotent re-sync.

    Prefers an exact ``id`` / ``AID_*`` / ``*_id`` column (first wins); returns
    None when none looks like a key, so the engine falls back to a row hash.
    """
    names = table.column_names()
    for n in names:
        if n.lower() == "id" or n.lower().startswith("aid_"):
            return n
    for n in names:
        if _ID_RE.match(n):
            return n
    return None


def _best_title_column(table) -> str:  # noqa: ANN001
    """First text-typed column that doesn't look like an id (else first column)."""
    for c in table.columns:
        if c.type == "text" and not _ID_RE.match(c.name):
            return c.name
    return table.columns[0].name if table.columns else ""


def auto_profile(dataset: RawDataset, *, table: str | None = None,
                 collection_name: str | None = None) -> Profile:
    """Zero-config flat profile: one source table → a Collection.

    Every column becomes a property (types from inference); the first text-like
    column is the title; a detected id column (``AID_*`` / ``id`` / ``*_id``)
    drives idempotent re-sync, falling back to a row-content hash. The
    general-user happy path (`--auto`).
    """
    src = dataset.tables[0] if table is None else dataset.table(table)
    if src is None:
        raise ProfileError("source has no tables to import")
    name = collection_name or src.name or "imported"
    type_map = {"number": "number", "date": "date", "bool": "checkbox", "text": "text"}
    properties = [
        {
            "key": _safe_key(c.name, i),
            "name": c.name,
            "type": type_map.get(c.type, "text"),
            "source": {"kind": "column", "column": c.name},
        }
        for i, c in enumerate(src.columns)
    ]
    return Profile(
        name=f"auto-{src.name}".lower(),
        source={"type": dataset.source_type, "path": dataset.source_path, "table": src.name},
        collection={
            "slug": _safe_slug(name),
            "name": name,
            "description": f"Imported from {dataset.source_type}.",
            "table": src.name,
            "id_column": _detect_id_column(src),
            "title_columns": [t] if (t := _best_title_column(src)) else [],
            "properties": properties,
            "infer_unmapped": False,      # auto already mapped every column
        },
        scopes={"collection": True, "graph": False, "finance": False, "tasks": False},
    )


def auto_profiles(dataset: RawDataset) -> list[Profile]:
    """One auto-profile per non-empty table — the 'import the whole database'
    path. Empty / column-less tables are skipped."""
    return [
        auto_profile(dataset, table=t.name)
        for t in dataset.tables
        if t.rows and t.columns
    ]


def _safe_key(name: str, idx: int) -> str:
    k = re.sub(r"[^a-z0-9_]+", "_", str(name).lower()).strip("_")
    k = k.lstrip("0123456789_")
    if not k or not k[0].isalpha():
        k = f"col_{idx + 1}"
    return k[:40]


def _safe_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-") or "imported"


def load_profile_file(path: str | Path) -> Profile:
    return Profile.from_yaml(Path(path).read_text(encoding="utf-8"))
