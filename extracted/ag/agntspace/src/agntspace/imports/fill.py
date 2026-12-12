"""Completing imported ledger rows IN PLACE — blank fields only.

A profile's ``finance`` section maps the columns that IDENTIFY a row's
content (date, amount, merchant, description, category, notes). Those feed
the change fingerprint, and a row whose fingerprint moved is retired and
re-committed from the source. Widening that mapping later is therefore
destructive: every existing row looks edited, and re-committing discards
the categories and projects a person has assigned since the import.

``finance.fill`` is the other half. Everything declared there:

* is written only where the stored field is BLANK (a zero amount counts as
  blank for money fields) — a value somebody set is never overwritten;
* is left out of the change fingerprint, so adding a fill mapping never
  makes an existing row look edited;
* reaches existing rows on the next run and new rows at commit, through
  the same decision (:func:`plan_fill`), so the two cannot drift.

The spec is plain profile data (Rule 12 — which column means what is the
user's mapping, not code)::

    fill:
      quantity:   {kind: column, column: Qty}
      unit_price: {kind: column, column: Unit_Price,
                   when: {source: {kind: column, column: Currency}, in: [SEK]}}
      tax:        {kind: column, column: VAT}
      tax_rate:   {kind: column, column: VAT_Rate, scale: 100, max: 100}
      amount:     [{kind: column, column: Debit}, {kind: column, column: Credit}]
      date:       [{kind: lookup, lookup: record_date}]
      project:
        source: {kind: lookup, lookup: record_project}
        map: {"Garden": garden-2024}        # source name -> existing project slug
        stamp: imported                     # provenance written beside the slug
      notes:
        - {label: Loan balance, source: {kind: column, column: Debt}, decimals: 2}
        - {label: Interest rate, source: {kind: column, column: Rate},
           scale: 100, decimals: 2, unit: "%"}
        - {label: Date uncertain in the source,
           flag: {kind: column, column: Date_Unsure}}

Every scalar entry is a source spec (``kind`` + ``column`` / ``lookup`` /
``const`` / ``aggregate``, as everywhere else in a profile) or a list of
them (first usable value wins), with optional ``when`` / ``scale`` /
``min`` / ``max``. A value outside ``min``..``max`` is dropped and counted,
never written. A project name with no ``map`` entry is reported by name
and never guessed.

A ``when`` is ``{source, in | not_in | truthy | empty}`` or a group
(``all: [...]`` / ``any: [...]``) of them. A number in ``in`` / ``not_in``
is compared as a number, a string as text.

A note entry takes ``decimals`` / ``scale`` / ``unit`` / ``unit_source`` /
``format: date|hyperlink`` / ``when``, and ``nonzero: true`` for a numeric
column whose 0 is a default and not a reading.

This module is pure: it resolves values and decides what may be written.
The engine performs the writes.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from agntspace.finance.dates import txn_date_problem
from agntspace.finance.types import USER_DECIDED_SOURCES

__all__ = [
    "FILL_FIELDS",
    "FillPlan",
    "FillValues",
    "apply_plan_to_new",
    "merge_notes",
    "plan_fill",
    "resolve_fill",
    "validate_fill",
]

# What a fill can complete, in reporting order.
FILL_FIELDS = (
    "quantity", "unit_price", "tax_rate", "amount", "tax", "date", "project", "notes",
)
_SCALAR_KEYS = (  # arch:deterministic - the ledger fields a fill may write; profile grammar, not strategy
    "quantity", "unit_price", "tax", "tax_rate", "amount", "date",
)
_DEFAULT_PROJECT_STAMP = "imported"
# Statuses whose rows are completed. An archived or rejected row is out of
# the person's active view; it is left exactly as it was and counted.
_FILLABLE_STATUSES = frozenset({"verified", "draft"})

Resolver = Callable[[dict[str, Any] | None], Any]


@dataclass(slots=True)
class FillValues:
    """What ONE source row offers. An empty string offers nothing."""

    quantity: str = ""
    unit_price: str = ""
    tax: str = ""
    tax_rate: str = ""
    amount: str = ""
    date: str = ""
    project_slug: str = ""
    project_stamp: str = _DEFAULT_PROJECT_STAMP
    note_lines: list[str] = field(default_factory=list)
    # Reported, never written.
    unmapped_project: str = ""
    unknown_project_slug: str = ""
    rejected: list[str] = field(default_factory=list)


@dataclass(slots=True)
class FillPlan:
    """What may be written to ONE stored row. Empty ``fields`` = nothing."""

    line: dict[str, str] = field(default_factory=dict)
    line_project: tuple[str, str] | None = None
    total: str | None = None
    tax: str | None = None
    date: str | None = None
    notes: str | None = None
    fields: list[str] = field(default_factory=list)
    skipped: str = ""
    rejected: list[str] = field(default_factory=list)
    # Set by the writer: planned fields the ledger refused. They are moved
    # out of ``fields`` so a count of completed rows is never a count of
    # attempts.
    failed: list[str] = field(default_factory=list)


# ── value coercion ──────────────────────────────────────────────────────


def _blank(value: Any) -> bool:
    return value is None or str(value).strip() == ""


def _to_float(value: Any) -> float | None:
    if _blank(value) or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        try:
            return float(str(value).strip().replace(" ", "").replace(",", "."))
        except (TypeError, ValueError):
            return None


def _is_zero(value: Any) -> bool:
    """A money field that holds nothing: blank, unparseable, or 0."""
    number = _to_float(value)
    return number is None or abs(number) < 0.005


def _trim(number: float, places: int) -> str:
    text = f"{number:.{places}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _price(number: float) -> str:
    """Two decimals, more only when the source really carries them."""
    text = _trim(number, 4)
    whole, _, frac = text.partition(".")
    return f"{whole}.{frac.ljust(2, '0')}"


def _truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value or "").strip().casefold() in {"true", "1", "yes", "y"}


def _one_line(value: Any) -> str:
    return " ".join(str(value).split())


def hyperlink_text(value: Any) -> str:
    """An Access hyperlink cell is ``display#address#subaddress#tip``.

    The sub-address is the part of the link after its own ``#`` (the page
    inside a notebook, the anchor on a page). Without it the link opens the
    container and not the thing it pointed at, so it stays on the address.
    """
    text = str(value or "").strip()
    if "#" not in text:
        return text
    parts = [p.strip() for p in text.split("#", 3)]
    display = parts[0]
    address = parts[1] if len(parts) > 1 else ""
    sub = parts[2] if len(parts) > 2 else ""
    target = f"{address}#{sub}" if address and sub else (address or sub)
    if display and target and display not in (target, address):
        return f"{display} {target}"
    return target or display


def _one_of(value: Any, text: str, options: Any) -> bool:
    """Is the value one of ``options``? A NUMBER in the list is compared as a
    number, so ``in: [1]`` matches a cell holding 1, 1.0 or "1,0"; a string
    is compared as text. A source that stores 1.0 where a profile says 1
    would otherwise never match, and a condition that never matches fills
    nothing without saying so."""
    for option in options or []:
        if isinstance(option, (int, float)) and not isinstance(option, bool):
            number = _to_float(value)
            if number is not None and number == float(option):
                return True
        elif text == str(option):
            return True
    return False


def _when(cond: dict[str, Any] | None, resolve: Resolver) -> bool:
    if not cond:
        return True
    if "all" in cond:
        parts = cond.get("all")
        if not isinstance(parts, list) or not all(
                isinstance(p, dict) and _when(p, resolve) for p in parts):
            return False
    if "any" in cond:
        parts = cond.get("any")
        # An empty or malformed group holds for nothing: a condition that
        # cannot be read must never let a write through.
        if not isinstance(parts, list) or not any(
                isinstance(p, dict) and _when(p, resolve) for p in parts):
            return False
    if "source" not in cond:
        return True
    value = resolve(cond.get("source"))
    text = "" if value is None else str(value).strip()
    if "in" in cond and not _one_of(value, text, cond.get("in")):
        return False
    if "not_in" in cond and _one_of(value, text, cond.get("not_in")):
        return False
    if "truthy" in cond and _truthy(value) != bool(cond["truthy"]):
        return False
    return not ("empty" in cond and (text == "") != bool(cond["empty"]))


def _candidates(spec: Any) -> list[dict[str, Any]]:
    if isinstance(spec, dict):
        return [spec]
    if isinstance(spec, list):
        return [s for s in spec if isinstance(s, dict)]
    return []


def _number(entry: dict[str, Any], resolve: Resolver) -> tuple[float | None, bool]:
    """(value, rejected) for one candidate after ``when``/``scale``/bounds."""
    if not _when(entry.get("when"), resolve):
        return None, False
    number = _to_float(resolve(entry))
    if number is None:
        return None, False
    number *= float(entry.get("scale", 1) or 1)
    low, high = entry.get("min"), entry.get("max")
    if (low is not None and number < float(low)) or (high is not None and number > float(high)):
        return None, True
    return number, False


def resolve_fill(
    spec: dict[str, Any] | None,
    resolve: Resolver,
    *,
    known_projects: set[str] | None = None,
) -> FillValues:
    """Resolve a ``finance.fill`` spec for one source row.

    ``resolve`` reads a source spec against that row (the engine's own
    resolver, so lookups and aggregates work here as everywhere else).
    ``known_projects`` — when given, a mapped project slug that does not
    exist is reported instead of written.
    """
    out = FillValues()
    if not spec:
        return out

    def first_number(key: str, *, skip_zero: bool) -> float | None:
        for entry in _candidates(spec.get(key)):
            number, rejected = _number(entry, resolve)
            if rejected:
                out.rejected.append(key)
                continue
            if number is None or (skip_zero and abs(number) < 0.005):
                continue
            return number
        return None

    quantity = first_number("quantity", skip_zero=True)
    if quantity is not None:
        out.quantity = _trim(quantity, 4)
    unit_price = first_number("unit_price", skip_zero=True)
    if unit_price is not None:
        out.unit_price = _price(unit_price)
    tax = first_number("tax", skip_zero=True)
    if tax is not None:
        out.tax = f"{tax:.2f}"
    tax_rate = first_number("tax_rate", skip_zero=False)
    if tax_rate is not None:
        out.tax_rate = _trim(tax_rate, 2)
    amount = first_number("amount", skip_zero=True)
    if amount is not None:
        out.amount = f"{abs(amount):.2f}"

    for entry in _candidates(spec.get("date")):
        if not _when(entry.get("when"), resolve):
            continue
        day = str(resolve(entry) or "")[:10]
        if not day:
            continue
        if txn_date_problem(day):
            out.rejected.append("date")
            continue
        out.date = day
        break

    project = spec.get("project")
    if isinstance(project, dict) and _when(project.get("when"), resolve):
        name = _one_line(resolve(project.get("source")) or "")
        if name:
            slug = str((project.get("map") or {}).get(name) or "").strip()
            if not slug:
                out.unmapped_project = name
            elif known_projects is not None and slug not in known_projects:
                out.unknown_project_slug = slug
            else:
                out.project_slug = slug
                out.project_stamp = str(project.get("stamp") or _DEFAULT_PROJECT_STAMP)

    for entry in spec.get("notes") or []:
        if not isinstance(entry, dict):
            continue
        label = _one_line(entry.get("label") or "")
        if not label or not _when(entry.get("when"), resolve):
            continue
        if "flag" in entry:
            if _truthy(resolve(entry.get("flag"))):
                out.note_lines.append(label)
            continue
        raw = resolve(entry.get("source"))
        if _blank(raw):
            continue
        number = _to_float(raw) if ("decimals" in entry or "scale" in entry) else None
        if number is not None:
            # A column whose default is 0 says nothing on most rows, and a
            # note line per row reading "0.00" buries the few that do.
            if entry.get("nonzero") and number == 0:
                continue
            number *= float(entry.get("scale", 1) or 1)
            text = f"{number:.{int(entry.get('decimals', 2))}f}"
        elif entry.get("format") == "date":
            text = str(raw)[:10]
        elif entry.get("format") == "hyperlink":
            text = hyperlink_text(raw)
        else:
            text = _one_line(raw)
        if not text:
            continue
        unit = _one_line(entry.get("unit") or "")
        if not unit and entry.get("unit_source"):
            unit = _one_line(resolve(entry.get("unit_source")) or "")
        out.note_lines.append(f"{label}: {text}{' ' + unit if unit else ''}")
    return out


# ── the decision ────────────────────────────────────────────────────────


def _label(line: str) -> str:
    return line.split(":", 1)[0].strip().casefold()


def merge_notes(existing: str | None, lines: list[str]) -> str | None:
    """``existing`` plus every labelled line it does not already carry.

    Returns ``None`` when nothing would be added. A line whose label is
    already present is left alone whatever its value — a fill never
    rewrites what is there.
    """
    current = existing or ""
    present = {_label(ln) for ln in current.splitlines() if ln.strip()}
    added: list[str] = []
    for line in lines:
        key = _label(line)
        if not key or key in present:
            continue
        present.add(key)
        added.append(line)
    if not added:
        return None
    head = current.rstrip()
    return "\n".join([head, *added]) if head else "\n".join(added)


def _status(txn: Any) -> str:
    status = getattr(txn, "status", "")
    return str(getattr(status, "value", status) or "")


def plan_fill(txn: Any, fill: FillValues) -> FillPlan:
    """Decide what ``fill`` may write to the stored transaction ``txn``.

    Blank-only by construction: every branch tests the stored value first.
    A line field needs exactly one line item (the shape an import writes) —
    on a row somebody has split, only the transaction-level fields apply.
    A project is written only where neither the line nor the transaction
    has one AND nobody has decided the blank: a slot a person cleared is an
    answer ("no project"), not a gap.
    """
    plan = FillPlan(rejected=list(fill.rejected))
    status = _status(txn)
    if status not in _FILLABLE_STATUSES:
        plan.skipped = status or "unknown"
        return plan

    items = tuple(getattr(txn, "items", ()) or ())
    line = items[0] if len(items) == 1 else None
    if line is None and (fill.quantity or fill.unit_price or fill.tax_rate or fill.amount):
        plan.skipped = "not_single_line"

    total = getattr(txn, "total", "")
    filled_total = ""
    if line is not None:
        if fill.quantity and _blank(getattr(line, "quantity", "")):
            plan.line["quantity"] = fill.quantity
            plan.fields.append("quantity")
        if fill.unit_price and _blank(getattr(line, "unit_price", "")):
            plan.line["unit_price"] = fill.unit_price
            plan.fields.append("unit_price")
        if fill.tax_rate and _blank(getattr(line, "tax_rate", "")):
            plan.line["tax_rate"] = fill.tax_rate
            plan.fields.append("tax_rate")
        if fill.amount and _is_zero(total) and _is_zero(getattr(line, "amount", "")):
            plan.line["amount"] = fill.amount
            plan.total = fill.amount
            filled_total = fill.amount
            plan.fields.append("amount")

    if fill.tax and _is_zero(getattr(txn, "tax", "")):
        ceiling = _to_float(filled_total or total) or 0.0
        if ceiling and float(fill.tax) > ceiling:
            plan.rejected.append("tax")
        else:
            plan.tax = fill.tax
            plan.fields.append("tax")

    if fill.date and _blank(getattr(txn, "txn_date", "")):
        plan.date = fill.date
        plan.fields.append("date")

    if fill.project_slug and line is not None:
        decided = {
            str(getattr(line, "project_source", "") or ""),
            str(getattr(txn, "project_source", "") or ""),
        } & USER_DECIDED_SOURCES
        unowned = _blank(getattr(line, "project_slug", "")) and _blank(
            getattr(txn, "project_slug", ""))
        if unowned and not decided:
            plan.line_project = (fill.project_slug, fill.project_stamp)
            plan.fields.append("project")

    merged = merge_notes(getattr(txn, "notes", ""), fill.note_lines)
    if merged is not None:
        plan.notes = merged
        plan.fields.append("notes")
    return plan


def apply_plan_to_new(txn: Any, plan: FillPlan) -> Any:
    """Fold ``plan`` into a not-yet-committed ``Transaction``.

    New rows take the same decision as stored ones (``plan_fill`` over the
    base row), so what a fill writes at commit and what it writes on a
    later run are one rule.
    """
    if not plan.fields:
        return txn
    items = tuple(txn.items)
    if items and (plan.line or plan.line_project):
        changes: dict[str, Any] = dict(plan.line)
        if plan.line_project:
            changes["project_slug"], changes["project_source"] = plan.line_project
        items = (replace(items[0], **changes), *items[1:])
    changes = {"items": items}
    if plan.total is not None:
        changes["total"] = plan.total
    if plan.tax is not None:
        changes["tax"] = plan.tax
    if plan.date is not None:
        changes["txn_date"] = plan.date
    if plan.notes is not None:
        changes["notes"] = plan.notes
    return replace(txn, **changes)


_SOURCE_KINDS = (  # arch:deterministic - the source kinds a profile can name; grammar, not strategy
    "column", "lookup", "const", "aggregate",
)


def validate_fill(
    spec: Any,
    lookups: dict[str, Any],
    *,
    aggregates: dict[str, Any] | None = None,
    columns: set[str] | None = None,
) -> list[str]:
    """Problems in a ``finance.fill`` block ([] when valid).

    ``columns`` — the finance table's columns, when the source is at hand. A
    fill that names a column the source does not have would otherwise run
    clean and fill nothing, and "0 fields filled" reads as "nothing was
    missing". ``aggregates`` — the profile's aggregates, for the same check
    on ``kind: aggregate``.
    """
    if spec is None:
        return []
    if not isinstance(spec, dict):
        return ["finance.fill must be a mapping"]
    problems: list[str] = []
    known = set(_SCALAR_KEYS) | {"project", "notes"}
    for key in spec:
        if key not in known:
            problems.append(f"finance.fill: unknown key {key!r}")

    def check_source(where: str, src: Any) -> None:
        if not isinstance(src, dict):
            problems.append(f"{where}: needs a source mapping")
            return
        kind = src.get("kind", "column")
        if kind not in _SOURCE_KINDS:
            problems.append(f"{where}: unknown source kind {kind!r}")
        elif kind == "lookup" and src.get("lookup") not in lookups:
            problems.append(f"{where}: lookup {src.get('lookup')!r} undefined")
        elif kind == "aggregate" and aggregates is not None and src.get("aggregate") not in aggregates:
            problems.append(f"{where}: aggregate {src.get('aggregate')!r} undefined")
        elif kind == "column":
            column = src.get("column")
            if not column:
                problems.append(f"{where}: needs a column")
            elif columns is not None and column not in columns:
                problems.append(f"{where}: column {column!r} not in the finance table")
        check_when(where, src.get("when"))

    def check_when(where: str, when: Any) -> None:
        if when is None:
            return
        if not isinstance(when, dict):
            problems.append(f"{where}.when must be a mapping")
            return
        groups = [g for g in ("all", "any") if g in when]
        for group in groups:
            parts = when.get(group)
            if not isinstance(parts, list) or not parts:
                problems.append(f"{where}.when.{group} must be a non-empty list of conditions")
                continue
            for part in parts:
                if isinstance(part, dict):
                    check_when(f"{where}.when.{group}", part)
                else:
                    problems.append(f"{where}.when.{group}: every entry must be a mapping")
        if "source" in when or not groups:
            check_source(f"{where}.when", when.get("source"))

    for key in _SCALAR_KEYS:
        if key in spec:
            entries = _candidates(spec[key])
            if not entries:
                problems.append(f"finance.fill.{key}: needs a source or a list of sources")
            for entry in entries:
                check_source(f"finance.fill.{key}", entry)
    project = spec.get("project")
    if project is not None:
        if not isinstance(project, dict):
            problems.append("finance.fill.project must be a mapping")
        else:
            check_source("finance.fill.project.source", project.get("source"))
            check_when("finance.fill.project", project.get("when"))
            if not isinstance(project.get("map") or {}, dict):
                problems.append("finance.fill.project.map must map source names to project slugs")
    notes = spec.get("notes")
    if notes is not None and not isinstance(notes, list):
        problems.append("finance.fill.notes must be a list")
    for i, entry in enumerate(notes if isinstance(notes, list) else []):
        where = f"finance.fill.notes[{i}]"
        if not isinstance(entry, dict) or not str(entry.get("label") or "").strip():
            problems.append(f"{where}: needs a label")
            continue
        check_source(where, entry.get("flag") if "flag" in entry else entry.get("source"))
        check_when(where, entry.get("when"))
        if entry.get("unit_source") is not None:
            check_source(f"{where}.unit_source", entry.get("unit_source"))
    return problems
