"""What an import's source says about each ledger row, for the duplicate audit.

A profile's ``finance.evidence`` block names it::

    finance:
      evidence:
        source_kind: register        # register | bank_export
        entered_at: {kind: column, column: Post_Time}
        source_item: {kind: lookup, lookup: txn_instance_key}

``source_kind`` says what the source IS: a register a person typed rows into
(every row deliberate) or a bank export (a duplicate can only come from
importing an overlapping export twice). The duplicate audit decides by it
(finance/duplicate_audit.py). ``entered_at`` is when the row was typed in;
``source_item`` the thing the row points at. The source row's own id is
recorded too, without being named here: the importer already knows it.

Written beside the row (``FinanceLedger.set_source_evidence``), never into
it: the evidence is outside the row fingerprint and changes no field a person
edits, so adding the block to a profile and re-running it completes rows the
same way ``finance.fill`` does, without replacing any.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from agntspace.finance.duplicate_audit import SOURCE_BANK_EXPORT, SOURCE_REGISTER
from agntspace.imports.fill import _SOURCE_KINDS as _FILL_SOURCE_KINDS

# The words the duplicate audit decides by: one vocabulary for both sides.
EVIDENCE_SOURCE_KINDS = (SOURCE_REGISTER, SOURCE_BANK_EXPORT)
_KEYS = ("source_kind", "entered_at", "source_item")  # arch:deterministic - the keys of the finance.evidence block; profile grammar, not strategy
# A value is named the same way a fill names one.
_VALUE_KINDS = _FILL_SOURCE_KINDS


def validate_evidence(
    spec: Any,
    lookups: dict[str, Any],
    *,
    aggregates: dict[str, Any] | None = None,
    columns: set[str] | None = None,
) -> list[str]:
    """Problems in a ``finance.evidence`` block ([] when valid).

    A block naming a column the source does not have would run clean and
    record nothing, which reads as "nothing to record" — so it is refused.
    """
    if spec is None:
        return []
    if not isinstance(spec, dict):
        return ["finance.evidence must be a mapping"]
    problems = [f"finance.evidence: unknown key {k!r}" for k in spec if k not in _KEYS]
    kind = spec.get("source_kind")
    if kind not in EVIDENCE_SOURCE_KINDS:
        problems.append(
            f"finance.evidence.source_kind must be one of {', '.join(EVIDENCE_SOURCE_KINDS)}"
        )
    for key in ("entered_at", "source_item"):
        src = spec.get(key)
        if src is None:
            continue
        where = f"finance.evidence.{key}"
        if not isinstance(src, dict):
            problems.append(f"{where}: needs a source mapping")
            continue
        value_kind = src.get("kind", "column")
        if value_kind not in _VALUE_KINDS:
            problems.append(f"{where}: unknown source kind {value_kind!r}")
        elif value_kind == "lookup" and src.get("lookup") not in lookups:
            problems.append(f"{where}: lookup {src.get('lookup')!r} undefined")
        elif value_kind == "aggregate" and aggregates is not None and src.get("aggregate") not in aggregates:
            problems.append(f"{where}: aggregate {src.get('aggregate')!r} undefined")
        elif value_kind == "column":
            column = src.get("column")
            if not column:
                problems.append(f"{where}: needs a column")
            elif columns is not None and column not in columns:
                problems.append(f"{where}: column {column!r} not in the finance table")
    return problems


def evidence_text(value: Any) -> str:
    """A source cell as stored evidence: a moment as ``YYYY-MM-DD HH:MM:SS``,
    a whole number without ``.0``, nothing as ""."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.replace(tzinfo=None).isoformat(sep=" ", timespec="seconds")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()
