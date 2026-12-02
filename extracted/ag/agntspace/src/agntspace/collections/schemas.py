"""Collections subsystem — typed property schemas (Phase 1).

A *collection* is a user-defined database: the user names it, declares a
typed property schema, and adds items. Each item is a markdown file whose
frontmatter carries the typed property values; the body is free-form notes.
The UI renders collections through the shared DatabaseViews components
(list / kanban / gallery / calendar).

This module is the PURE layer — property-type validation, value coercion,
slug derivation. No I/O, no service state. Everything here is testable
without a vault.

Architectural invariants:
    1. ``PROPERTY_TYPES`` is a closed enum. Adding an 8th type (e.g.
       ``relation`` in Phase 2) requires touching this constant + the
       validator dispatch + the UI's typed editor + tests in one PR —
       a deliberate cross-cutting change, never silent.
    2. Property KEYS are stable technical identifiers (ASCII snake_case,
       per Rule 11) — the user-facing label lives in the property's
       ``name`` field. Keys never collide with the system-managed
       frontmatter fields (``RESERVED_PROPERTY_KEYS``).
    3. Validation is strict on WRITE, permissive on READ. ``validate_value``
       rejects out-of-vocabulary selects, non-numeric numbers, malformed
       dates at write time; readers pass stored values through untouched so
       a schema edit never makes existing items unreadable.
    4. The full Phase-2 set shipped 2026-08-27. ``person`` (people-manager
       v1/v2): value is the person's name or contact-card slug — a plain
       string on purpose, so naming someone who has no card yet is never a
       write error; the UI links the value to its card at render time.
       ``relation``: links to items of a TARGET collection (Notion-style
       collection→collection — the old "needs entity-registry integration"
       parenthetical predates ``person``, which covers the entity case);
       value is a list of target item slugs, shape-checked here and
       referentially checked by the service at write time. ``rollup`` /
       ``formula`` are COMPUTED (``COMPUTED_TYPES``): derived at read time
       by the service's ``_enrich_computed``, rejected as stored values,
       and their definitions (relation_key/target_key/aggregation, or the
       ast-whitelisted ``expression`` — see ``collections/formula.py``)
       are validated at SCHEMA write time so a broken definition is a 400,
       never a silently-None column.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any

# arch:deterministic — closed enum of property types; the engine, the typed
# UI editor, and the view-eligibility logic all assume this exact set.
PROPERTY_TYPES: tuple[str, ...] = (
    "text",          # free-form single-line string
    "number",        # int or float
    "select",        # one value from the property's declared options
    "multi_select",  # zero or more values from the declared options
    "date",          # ISO-8601 date (YYYY-MM-DD); full timestamps accepted, date part kept
    "checkbox",      # boolean
    "url",           # http(s) URL string
    "person",        # a person — name or contact-card slug (see module docstring)
    "relation",      # links to items of a TARGET collection (list of item slugs)
    "rollup",        # COMPUTED: aggregate over a target property through a relation
    "formula",       # COMPUTED: safe expression over this item's own values
)

# Types whose definition REQUIRES a non-empty ``options`` list.
OPTION_TYPES: frozenset[str] = frozenset({"select", "multi_select"})

# COMPUTED types are derived at READ time and never stored: writing a
# value under a computed key is a validation error, and the read path
# (service ``_enrich_computed``) overwrites anything a hand-edited file
# might carry — the computation is the truth.
COMPUTED_TYPES: frozenset[str] = frozenset({"rollup", "formula"})

# arch:deterministic — closed aggregation vocabulary for rollups, a 1:1
# dispatch like PROPERTY_TYPES itself, not tunable policy. ``count``
# counts the RESOLVED related items (dangling refs are not items —
# Rule 20); the numeric aggregations skip non-numeric target values.
ROLLUP_AGGREGATIONS: tuple[str, ...] = ("count", "sum", "avg", "min", "max")

# Frontmatter fields the SYSTEM manages on every item. Property keys must
# never collide with these — item frontmatter nests user values under a
# dedicated ``properties:`` mapping precisely so this stays a shallow check.
RESERVED_PROPERTY_KEYS: frozenset[str] = frozenset({
    "slug", "title", "created_at", "updated_at", "properties",
})

# Property keys: ASCII snake_case identifiers, 1-40 chars, must start with
# a letter. Per Rule 11 keys are technical identifiers; labels are the
# user-facing text.
_PROPERTY_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")

_SLUG_BAD = re.compile(r"[^a-z0-9]+")

# Hard bounds — runaway guards, not strategy (Rule 20: a cap is visible,
# never silent; the service surfaces a clear error when these trip).
MAX_PROPERTIES_PER_COLLECTION = 40   # arch:deterministic — runaway guard
MAX_OPTIONS_PER_PROPERTY = 100       # arch:deterministic — runaway guard
MAX_MULTI_SELECT_VALUES = 50         # arch:deterministic — runaway guard


def is_valid_property_type(t: object) -> bool:
    """Pure predicate used by service + route layers."""
    return isinstance(t, str) and t in PROPERTY_TYPES


def is_valid_property_key(key: object) -> bool:
    """Keys are ASCII snake_case, non-reserved."""
    return (
        isinstance(key, str)
        and bool(_PROPERTY_KEY_RE.match(key))
        and key not in RESERVED_PROPERTY_KEYS
    )


def derive_slug(name: str) -> str:
    """Deterministic URL-safe slug from a user-facing name.

    NFKD-folds diacritics, lowercases, collapses non-alphanumeric runs to
    single hyphens. Mirrors the career subsystem's slug shape. Collections
    slugs are their OWN namespace (folder names under agntspace-collections/),
    deliberately separate from the wiki article-slug surface guarded by
    tests/arch/test_canonical_slug_derivation.py.
    """
    if not isinstance(name, str):
        return ""
    folded = unicodedata.normalize("NFKD", name)
    ascii_form = folded.encode("ascii", "ignore").decode("ascii").lower()
    slug = _SLUG_BAD.sub("-", ascii_form).strip("-")
    return slug


def derive_property_key(name: str) -> str:
    """Auto-derive a snake_case key from a property's display name.

    ``"Finished On"`` → ``"finished_on"``. Returns ``""`` when nothing
    usable survives (caller surfaces the error).
    """
    slug = derive_slug(name).replace("-", "_")
    # Keys must start with a letter — strip leading digits/underscores.
    slug = slug.lstrip("0123456789_")
    return slug[:40]


def normalize_property_def(raw: object) -> dict[str, Any]:
    """Validate + normalize one property definition.

    Accepted input shape (from API / YAML):
        {"key": "status", "name": "Status", "type": "select",
         "options": ["todo", "doing", "done"]}

    ``key`` may be omitted — it is derived from ``name``. ``options`` is
    required for select/multi_select, forbidden-but-ignored otherwise.

    Returns the canonical dict ``{key, name, type, options}``.
    Raises ``ValueError`` with a human-readable message on any violation —
    the route layer maps these to HTTP 400.
    """
    if not isinstance(raw, dict):
        raise ValueError(f"property definition must be an object, got {type(raw).__name__}")

    name = str(raw.get("name") or "").strip()
    if not name:
        raise ValueError("property 'name' is required and must be non-empty")

    ptype = raw.get("type")
    if not is_valid_property_type(ptype):
        raise ValueError(
            f"property {name!r} has invalid type {ptype!r} — "
            f"must be one of {', '.join(PROPERTY_TYPES)}"
        )

    key = str(raw.get("key") or "").strip() or derive_property_key(name)
    if not is_valid_property_key(key):
        raise ValueError(
            f"property key {key!r} (for {name!r}) is invalid — keys must be "
            f"ASCII snake_case starting with a letter, max 40 chars, and must "
            f"not be one of the reserved fields {sorted(RESERVED_PROPERTY_KEYS)}"
        )

    options: list[str] = []
    if ptype in OPTION_TYPES:
        raw_options = raw.get("options")
        if not isinstance(raw_options, list) or not raw_options:
            raise ValueError(
                f"property {name!r} of type {ptype!r} requires a non-empty "
                f"'options' list"
            )
        seen: set[str] = set()
        for opt in raw_options:
            opt_str = str(opt).strip()
            if not opt_str:
                continue
            if opt_str not in seen:
                seen.add(opt_str)
                options.append(opt_str)
        if not options:
            raise ValueError(f"property {name!r} options are all empty strings")
        if len(options) > MAX_OPTIONS_PER_PROPERTY:
            raise ValueError(
                f"property {name!r} has {len(options)} options — "
                f"max is {MAX_OPTIONS_PER_PROPERTY}"
            )

    out: dict[str, Any] = {"key": key, "name": name, "type": ptype, "options": options}

    # Type-specific definition fields. Only the fields a type USES are
    # carried into the canonical dict, so pre-existing schema.yaml files
    # (and their readers) stay byte-compatible.
    if ptype == "relation":
        target = derive_slug(str(raw.get("target") or ""))
        if not target:
            raise ValueError(
                f"property {name!r} of type 'relation' requires a 'target' "
                f"collection slug"
            )
        out["target"] = target
    elif ptype == "rollup":
        relation_key = str(raw.get("relation_key") or "").strip()
        if not is_valid_property_key(relation_key):
            raise ValueError(
                f"property {name!r} of type 'rollup' requires a valid "
                f"'relation_key' naming a relation property on this collection"
            )
        aggregation = str(raw.get("aggregation") or "").strip()
        if aggregation not in ROLLUP_AGGREGATIONS:
            raise ValueError(
                f"property {name!r} aggregation must be one of "
                f"{', '.join(ROLLUP_AGGREGATIONS)} (got {aggregation!r})"
            )
        target_key = str(raw.get("target_key") or "").strip()
        if aggregation != "count" and not is_valid_property_key(target_key):
            raise ValueError(
                f"property {name!r} of type 'rollup' requires a valid "
                f"'target_key' (the property to aggregate on the target "
                f"collection) for aggregation {aggregation!r}"
            )
        out["relation_key"] = relation_key
        out["target_key"] = target_key
        out["aggregation"] = aggregation
    elif ptype == "formula":
        from agntspace.collections.formula import FormulaError, parse_formula
        expression = str(raw.get("expression") or "").strip()
        try:
            parse_formula(expression)
        except FormulaError as exc:
            raise ValueError(f"property {name!r}: {exc}") from exc
        out["expression"] = expression

    return out


def normalize_properties(raw_list: object) -> list[dict[str, Any]]:
    """Validate a full property-definition list. Enforces key uniqueness."""
    if raw_list is None:
        return []
    if not isinstance(raw_list, list):
        raise ValueError(f"'properties' must be a list, got {type(raw_list).__name__}")
    if len(raw_list) > MAX_PROPERTIES_PER_COLLECTION:
        raise ValueError(
            f"{len(raw_list)} properties declared — max is "
            f"{MAX_PROPERTIES_PER_COLLECTION} per collection"
        )
    normalized: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for raw in raw_list:
        prop = normalize_property_def(raw)
        if prop["key"] in seen_keys:
            raise ValueError(f"duplicate property key {prop['key']!r}")
        seen_keys.add(prop["key"])
        normalized.append(prop)

    # Cross-property validation — computed properties reference siblings,
    # and a broken reference must fail the SCHEMA write, not surface as a
    # silently-None column later. (The service's READ path runs the same
    # check permissively via ``cross_reference_errors`` and drops the
    # offenders — a hand-edited schema never bricks the collection.)
    errors = cross_reference_errors(normalized)
    if errors:
        raise ValueError(errors[0][1])
    return normalized


def cross_reference_errors(
    properties: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    """``(offending_key, message)`` for every computed property whose
    sibling references do not hold. Pure — callable on a per-property
    normalized list (the read path) as well as a full write-path list."""
    errors: list[tuple[str, str]] = []
    by_key = {p["key"]: p for p in properties}
    for prop in properties:
        if prop["type"] == "rollup":
            rel = by_key.get(prop.get("relation_key", ""))
            if rel is None or rel["type"] != "relation":
                errors.append((prop["key"], (
                    f"rollup {prop['key']!r}: relation_key "
                    f"{prop.get('relation_key')!r} must name a 'relation' "
                    f"property on this collection"
                )))
        elif prop["type"] == "formula":
            from agntspace.collections.formula import (
                FormulaError,
                parse_formula,
                referenced_names,
            )
            try:
                refs = referenced_names(parse_formula(prop.get("expression", "")))
            except FormulaError as exc:
                errors.append((prop["key"], f"formula {prop['key']!r}: {exc}"))
                continue
            for ref in sorted(refs):
                referee = by_key.get(ref)
                if referee is None:
                    errors.append((prop["key"], (
                        f"formula {prop['key']!r} references unknown "
                        f"property {ref!r}"
                    )))
                elif referee["type"] == "formula":
                    # Stored + rollup values are inputs; formula-on-formula
                    # would need dependency ordering / cycle detection —
                    # rejected at the schema boundary instead of half-working.
                    errors.append((prop["key"], (
                        f"formula {prop['key']!r} references formula "
                        f"{ref!r} — formulas may reference stored and "
                        f"rollup properties, not other formulas"
                    )))
    return errors


# ── Per-type value validation / coercion (strict on write) ─────────

def _validate_text(prop: dict, value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    raise ValueError(f"property {prop['key']!r} expects text, got {type(value).__name__}")


def _validate_number(prop: dict, value: Any) -> int | float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):  # bool is an int subclass — reject explicitly
        raise ValueError(f"property {prop['key']!r} expects a number, got a boolean")
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            return int(text)
        except ValueError:
            try:
                return float(text)
            except ValueError:
                pass
    raise ValueError(f"property {prop['key']!r} expects a number, got {value!r}")


def _validate_select(prop: dict, value: Any) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError(f"property {prop['key']!r} expects a select option string")
    if value not in prop.get("options", []):
        raise ValueError(
            f"property {prop['key']!r}: {value!r} is not one of the declared "
            f"options {prop.get('options', [])}"
        )
    return value


def _validate_multi_select(prop: dict, value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        raise ValueError(f"property {prop['key']!r} expects a list of option strings")
    if len(value) > MAX_MULTI_SELECT_VALUES:
        raise ValueError(
            f"property {prop['key']!r}: {len(value)} values — max is "
            f"{MAX_MULTI_SELECT_VALUES}"
        )
    options = prop.get("options", [])
    out: list[str] = []
    seen: set[str] = set()
    for v in value:
        if not isinstance(v, str):
            raise ValueError(f"property {prop['key']!r}: non-string value {v!r}")
        if v not in options:
            raise ValueError(
                f"property {prop['key']!r}: {v!r} is not one of the declared "
                f"options {options}"
            )
        if v not in seen:
            seen.add(v)
            out.append(v)
    return out


def _validate_date(prop: dict, value: Any) -> str:
    if value is None or value == "":
        return ""
    # YAML may have already parsed an unquoted date into a date object.
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        text = value.strip()
        # Accept full ISO timestamps; keep the date part.
        candidate = text[:10]
        try:
            date.fromisoformat(candidate)
            return candidate
        except ValueError:
            pass
    raise ValueError(
        f"property {prop['key']!r} expects an ISO date (YYYY-MM-DD), got {value!r}"
    )


def _validate_checkbox(prop: dict, value: Any) -> bool:
    if value is None or value == "":
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "yes", "1", "on", "checked"}:
            return True
        if lowered in {"false", "no", "0", "off", "unchecked"}:
            return False
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    raise ValueError(f"property {prop['key']!r} expects a boolean, got {value!r}")


def _validate_person(prop: dict, value: Any) -> str:
    """A person value is the referenced person's name or contact-card slug.

    Deliberately a plain stripped string: requiring an existing card would
    make "attendee: Bob" a write error until Bob has a card, which punishes
    exactly the flow the contact-candidate detector exists to close later.
    The UI resolves the value against the contacts collection at render
    time and links it when it matches.
    """
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(
            f"property {prop['key']!r} expects a person name or contact slug "
            f"(string), got {type(value).__name__}"
        )
    return value.strip()


def _validate_relation(prop: dict, value: Any) -> list[str]:
    """A relation value is a list of TARGET-collection item slugs. Shape
    only here (the pure layer has no I/O); the service verifies each slug
    resolves to a real item at write time. A bare string is accepted as a
    one-element list (the LLM tools often produce that shape)."""
    if value is None or value == "":
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        raise ValueError(
            f"property {prop['key']!r} expects a list of item slugs from "
            f"collection {prop.get('target', '?')!r}"
        )
    out: list[str] = []
    seen: set[str] = set()
    for entry in value:
        if not isinstance(entry, str) or not entry.strip():
            raise ValueError(
                f"property {prop['key']!r}: relation entries must be "
                f"non-empty item slugs"
            )
        slug = entry.strip()
        if slug not in seen:
            seen.add(slug)
            out.append(slug)
    if len(out) > MAX_MULTI_SELECT_VALUES:
        raise ValueError(
            f"property {prop['key']!r} has {len(out)} related items — "
            f"max is {MAX_MULTI_SELECT_VALUES}"
        )
    return out


def _reject_computed(prop: dict, value: Any) -> Any:
    raise ValueError(
        f"property {prop['key']!r} is a {prop.get('type')} — its value is "
        f"computed at read time and cannot be stored"
    )


def _validate_url(prop: dict, value: Any) -> str:
    if value is None or value == "":
        return ""
    if not isinstance(value, str):
        raise ValueError(f"property {prop['key']!r} expects a URL string")
    text = value.strip()
    if not (text.startswith("http://") or text.startswith("https://")):
        raise ValueError(
            f"property {prop['key']!r}: URLs must start with http:// or "
            f"https:// (got {text[:60]!r})"
        )
    return text


# Dispatch table — one validator per closed-enum type. Adding a type means
# extending PROPERTY_TYPES AND this table; the sanity assert below catches
# drift at import time.
_VALIDATORS = {  # arch:deterministic — 1:1 dispatch over the closed PROPERTY_TYPES enum
    "text": _validate_text,
    "number": _validate_number,
    "select": _validate_select,
    "multi_select": _validate_multi_select,
    "date": _validate_date,
    "checkbox": _validate_checkbox,
    "url": _validate_url,
    "person": _validate_person,
    "relation": _validate_relation,
    "rollup": _reject_computed,
    "formula": _reject_computed,
}

assert set(_VALIDATORS.keys()) == set(PROPERTY_TYPES), (
    "_VALIDATORS must cover PROPERTY_TYPES exactly. Drift: "
    f"{set(_VALIDATORS.keys()) ^ set(PROPERTY_TYPES)}"
)


def validate_value(prop: dict[str, Any], value: Any) -> Any:
    """Validate + coerce one value against its property definition.

    Raises ``ValueError`` on type violations / out-of-vocabulary selects.
    Empty values are always legal (text→"", number→None, select→"",
    multi_select→[], date→"", checkbox→False, url→"").
    """
    validator = _VALIDATORS.get(prop.get("type", ""))
    if validator is None:
        raise ValueError(f"property {prop.get('key')!r} has unknown type {prop.get('type')!r}")
    return validator(prop, value)


def validate_item_values(
    properties: list[dict[str, Any]],
    values: object,
) -> dict[str, Any]:
    """Validate a values mapping against a collection's schema.

    Only keys present in ``values`` are validated + returned (partial
    updates merge at the service layer). Unknown keys are rejected loudly —
    silently dropping them would make the typed editor lie about what was
    saved.
    """
    if values is None:
        return {}
    if not isinstance(values, dict):
        raise ValueError(f"'values' must be an object, got {type(values).__name__}")
    by_key = {p["key"]: p for p in properties}
    out: dict[str, Any] = {}
    for key, value in values.items():
        prop = by_key.get(key)
        if prop is None:
            raise ValueError(
                f"unknown property key {key!r} — declared keys: "
                f"{sorted(by_key.keys())}"
            )
        out[key] = validate_value(prop, value)
    return out


__all__ = [
    "COMPUTED_TYPES",
    "cross_reference_errors",
    "MAX_MULTI_SELECT_VALUES",
    "MAX_OPTIONS_PER_PROPERTY",
    "MAX_PROPERTIES_PER_COLLECTION",
    "OPTION_TYPES",
    "PROPERTY_TYPES",
    "ROLLUP_AGGREGATIONS",
    "RESERVED_PROPERTY_KEYS",
    "derive_property_key",
    "derive_slug",
    "is_valid_property_key",
    "is_valid_property_type",
    "normalize_properties",
    "normalize_property_def",
    "validate_item_values",
    "validate_value",
]
