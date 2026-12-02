"""Generic tabular intermediate — the boundary every source adapter targets.

An adapter (CSV / Excel / SQLite / Access) turns a file into a ``RawDataset``:
a set of named tables, each with typed columns + rows of plain dicts. Nothing
source-specific (no Access column names, no sheet quirks) survives past this
layer — the profile engine and the introspection preview consume only this.

``RawDataset`` is JSON-serializable: it doubles as the introspection wire
shape AND the test-fixture format, so the whole engine is testable offline
without any real CSV/DB.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any

__all__ = [
    "Column",
    "RawDataset",
    "RawTable",
    "infer_column_type",
]

# Column logical types — deliberately small, map cleanly onto collection
# property types (text/number/date/checkbox) and graph literal handling.
COLUMN_TYPES = ("text", "number", "date", "bool")

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2})?")
_INT_RE = re.compile(r"^-?\d+$")
_FLOAT_RE = re.compile(r"^-?\d+([.,]\d+)?$")


def _looks_bool(v: str) -> bool:
    return v.strip().lower() in {"true", "false", "yes", "no", "0", "1"}


def json_safe(value: Any) -> Any:
    """Coerce an adapter cell to a JSON-serializable scalar.

    SQLite/Access/Excel return datetime / Decimal / bytes — none survive a JSON
    round-trip. datetime→ISO, date→ISO, Decimal/other-number→float, bytes→a
    placeholder, everything else→str (unless already a JSON-native scalar).
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="seconds")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"<binary {len(bytes(value))}b>"
    try:
        return float(value)  # Decimal and friends
    except (TypeError, ValueError):
        return str(value)


def infer_column_type(values: list[Any]) -> str:
    """Best-effort logical type from a column's sample values.

    Empty/None are ignored. Returns one of COLUMN_TYPES; defaults to ``text``
    when the sample is empty or mixed. Pure + deterministic.
    """
    seen = [v for v in values if v is not None and str(v).strip() != ""]
    if not seen:
        return "text"
    n = len(seen)
    n_bool = n_num = n_date = 0
    for v in seen:
        if isinstance(v, bool):
            n_bool += 1
            continue
        if isinstance(v, (int, float)):
            n_num += 1
            continue
        if isinstance(v, (datetime, date)):
            n_date += 1
            continue
        s = str(v).strip()
        if _DATE_RE.match(s):
            n_date += 1
        elif _INT_RE.match(s) or _FLOAT_RE.match(s):
            n_num += 1
        elif _looks_bool(s):
            n_bool += 1
    # require a clear majority (≥90%) to claim a non-text type
    if n_date >= 0.9 * n:
        return "date"
    if n_num >= 0.9 * n:
        return "number"
    if n_bool >= 0.9 * n and n_bool > 0:
        return "bool"
    return "text"


@dataclass(slots=True)
class Column:
    name: str
    type: str = "text"
    samples: list[str] = field(default_factory=list)


@dataclass(slots=True)
class RawTable:
    name: str
    columns: list[Column] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)

    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    def index_by(self, key_column: str) -> dict[Any, dict[str, Any]]:
        """Build a {key_value: row} index for FK lookups (last write wins)."""
        out: dict[Any, dict[str, Any]] = {}
        for row in self.rows:
            key = row.get(key_column)
            if key is not None:
                out[key] = row
        return out


@dataclass(slots=True)
class RawDataset:
    source_type: str = ""          # csv | xlsx | sqlite | access
    source_path: str = ""
    extracted_at: str = ""
    tables: list[RawTable] = field(default_factory=list)

    def table(self, name: str) -> RawTable | None:
        for t in self.tables:
            if t.name == name:
                return t
        return None

    def table_names(self) -> list[str]:
        return [t.name for t in self.tables]

    # ── JSON round-trip ──

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> RawDataset:
        if not isinstance(raw, dict):
            raise ValueError("RawDataset must be a mapping")
        tables: list[RawTable] = []
        for t in raw.get("tables") or []:
            if not isinstance(t, dict):
                continue
            cols = [
                Column(name=str(c.get("name", "")), type=str(c.get("type", "text")),
                       samples=list(c.get("samples") or []))
                for c in (t.get("columns") or []) if isinstance(c, dict)
            ]
            tables.append(RawTable(
                name=str(t.get("name", "")),
                columns=cols,
                rows=list(t.get("rows") or []),
            ))
        return cls(
            source_type=str(raw.get("source_type") or ""),
            source_path=str(raw.get("source_path") or ""),
            extracted_at=str(raw.get("extracted_at") or ""),
            tables=tables,
        )


def build_table(name: str, rows: list[dict[str, Any]], *, column_order: list[str] | None = None,
                sample_n: int = 5) -> RawTable:
    """Assemble a RawTable from dict rows: infer column types + collect samples.

    ``column_order`` pins the column order (e.g. CSV header order / sheet order);
    when omitted, columns are discovered from the union of row keys in first-seen
    order. Shared by every adapter so type inference + sampling are identical.
    """
    # Coerce every cell to a JSON-safe scalar up front so the dataset
    # round-trips and type inference sees normalized values.
    rows = [{k: json_safe(v) for k, v in row.items()} for row in rows]
    names: list[str] = list(column_order) if column_order else []
    if not names:
        seen: set[str] = set()
        for row in rows:
            for k in row:
                if k not in seen:
                    seen.add(k)
                    names.append(k)
    columns: list[Column] = []
    for cname in names:
        col_values = [row.get(cname) for row in rows]
        samples = [str(v) for v in col_values if v is not None and str(v).strip() != ""][:sample_n]
        columns.append(Column(name=cname, type=infer_column_type(col_values), samples=samples))
    return RawTable(name=name, columns=columns, rows=rows)
