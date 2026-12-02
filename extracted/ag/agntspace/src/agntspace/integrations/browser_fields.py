"""Form-field classes + masking for the submit card (bots B3, 2026-09-05).

A ``browser_submit`` confirmation carries the LITERAL payload the form is
about to send — method, action URL, and every field with its value — the
same rule that makes ``run_command`` show its argv (plan-dock §4.3). But a
literal payload can contain a password, a card number, a personal identity
number. So every field is CLASSED before it is rendered anywhere:

* ``secret``    — never rendered, never typed by the agent, never stored
                  (password, one-time code, card security code). The DOM
                  probe already blanks these before Python sees them; this
                  module is the second gate.
* ``financial`` — masked to the last four characters (card / account / IBAN).
* ``pii``       — masked to the first character (email, phone, national id,
                  full address, date of birth).
* ``""``        — an ordinary field; rendered in full (bounded).

What a class MEANS (how it is masked) is engine; WHICH fields fall in a
class is strategy and lives in ``_meta/browser-computer/config/computer.yaml``
under ``fields:`` (Rule 12) — a type list, an ``autocomplete`` token list and
a multilingual name/placeholder pattern list per class. The engine is a
pure function over those rules.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

__all__ = ["FIELD_CLASSES", "FieldRules", "classify_field", "load_field_rules", "mask_fields", "mask_value", "render_payload"]

FIELD_CLASSES = ("secret", "financial", "pii")  # arch:deterministic — closed vocabulary; the masking rule per class is engine, membership is YAML

_MAX_VALUE_CHARS = 120
_MAX_FIELDS = 60


@dataclass
class _ClassRule:
    types: set[str] = field(default_factory=set)
    autocomplete: set[str] = field(default_factory=set)
    patterns: list[re.Pattern[str]] = field(default_factory=list)


@dataclass
class FieldRules:
    """Compiled ``fields:`` rules — ordered secret → financial → pii so the
    most protective class wins when a field matches several."""

    classes: dict[str, _ClassRule] = field(default_factory=dict)

    def rule(self, cls: str) -> _ClassRule:
        return self.classes.setdefault(cls, _ClassRule())


def _compile(patterns: Any) -> list[re.Pattern[str]]:
    out: list[re.Pattern[str]] = []
    if isinstance(patterns, dict):  # {lang: [words]} — the shared multilingual shape
        items = [w for words in patterns.values() if isinstance(words, list) for w in words]
    elif isinstance(patterns, list):
        items = list(patterns)
    else:
        items = []
    for raw in items:
        text = str(raw or "").strip()
        if not text:
            continue
        try:
            out.append(re.compile(text, re.IGNORECASE))
        except re.error:
            out.append(re.compile(re.escape(text), re.IGNORECASE))
    return out


def load_field_rules(config: dict | None) -> FieldRules:
    """``computer.yaml`` → :class:`FieldRules`. Missing sections yield an
    empty rule set, which classifies everything as ordinary — so a vault
    whose YAML predates B3 masks nothing rather than crashing; the shipped
    YAML always carries the three classes."""
    rules = FieldRules()
    cfg = dict((config or {}).get("fields") or {})
    classes = dict(cfg.get("classes") or {})
    for cls in FIELD_CLASSES:
        spec = dict(classes.get(cls) or {})
        rule = rules.rule(cls)
        rule.types = {str(t).strip().lower() for t in (spec.get("types") or []) if str(t).strip()}
        rule.autocomplete = {str(t).strip().lower() for t in (spec.get("autocomplete") or []) if str(t).strip()}
        rule.patterns = _compile(spec.get("name_patterns"))
    return rules


def classify_field(rules: FieldRules, *, name: str = "", type: str = "", autocomplete: str = "",
                   placeholder: str = "", label: str = "") -> str:
    """The field's class, or ``""``. Order is protective: the first class
    whose ANY criterion matches wins, and ``secret`` is checked first."""
    ftype = (type or "").strip().lower()
    ac = (autocomplete or "").strip().lower()
    hay = " ".join(s for s in (name, placeholder, label) if s).strip()
    for cls in FIELD_CLASSES:
        rule = rules.classes.get(cls)
        if rule is None:
            continue
        if ftype and ftype in rule.types:
            return cls
        if ac and any(ac == tok or ac.endswith(" " + tok) or ac.startswith(tok + " ") for tok in rule.autocomplete):
            return cls
        if hay and any(p.search(hay) for p in rule.patterns):
            return cls
    return ""


def mask_value(cls: str, value: Any) -> str:
    """How a classed value appears on a card. ``secret`` never appears at
    all — not even its length, which for a PIN is the whole secret."""
    if cls == "secret":
        return "••••"
    text = "" if value is None else str(value)
    if cls == "financial":
        digits = re.sub(r"\s+", "", text)
        return ("•••• " + digits[-4:]) if len(digits) > 4 else ("••••" if digits else "")
    if cls == "pii":
        return (text[:1] + "…") if len(text) > 1 else ("…" if text else "")
    if len(text) > _MAX_VALUE_CHARS:
        return text[:_MAX_VALUE_CHARS] + "…"
    return text


def mask_fields(rules: FieldRules, fields: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The card-safe view of a form's fields: name, type, class, masked
    value. The raw value of a classed field is NOT in the output — this is
    what reaches the chat card, a channel message and the decision row."""
    out: list[dict[str, Any]] = []
    for raw in list(fields or [])[:_MAX_FIELDS]:
        if not isinstance(raw, dict):
            continue
        cls = classify_field(
            rules, name=str(raw.get("name") or ""), type=str(raw.get("type") or ""),
            autocomplete=str(raw.get("autocomplete") or ""), placeholder=str(raw.get("placeholder") or ""),
            label=str(raw.get("label") or ""),
        )
        out.append({
            "name": str(raw.get("name") or "")[:80],
            "type": str(raw.get("type") or "")[:24],
            "class": cls,
            "value": mask_value(cls, raw.get("value")),
            "empty": raw.get("value") in (None, ""),
        })
    return out


def render_payload(method: str, url: str, fields: list[dict[str, Any]], *, host_line: str = "") -> str:
    """The literal, line-per-field text the confirmation card shows — the
    browser_submit sibling of ``$ argv (in cwd)``. Callers pass ALREADY
    MASKED fields (``mask_fields``); this only formats."""
    lines = [f"{(method or 'POST').upper()} {url}"]
    if host_line:
        lines.append(host_line)
    for f in fields:
        name = f.get("name") or "(unnamed)"
        cls = f" [{f['class']}]" if f.get("class") else ""
        val = "(empty)" if f.get("empty") and not f.get("class") else str(f.get("value") or "")
        lines.append(f"  {name}{cls} = {val}")
    if not fields:
        lines.append("  (no fields)")
    return "\n".join(lines)
