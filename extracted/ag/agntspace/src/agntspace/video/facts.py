"""Facts with an origin (VID1-14 spec section 5), as pure functions.

A template marks the params that state a fact (``fact: number | quote |
name | date | claim`` in its YAML). An overlay carries ``origins``: for each
fact param, where the value came from:

- ``{"kind": "transcript", "start_word": i, "end_word": j}``
- ``{"kind": "person"}`` (the person typed or confirmed it)
- ``{"kind": "source", "ref": "..."}`` (a path or URL the person gave)

:func:`check_origin` says whether a transcript passage really contains the
value. Matching is deterministic and language-agnostic: numbers are read
from digits in any script under both decimal conventions, text is compared
as Unicode-casefolded word tokens. Number WORDS are not parsed; a value the
speaker only said in words fails with a remedy rather than a guess.
"""

from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any

__all__ = [
    "ORIGIN_KINDS", "FactProblem", "check_origin", "fact_params", "numbers_in", "origin_problems",
    "tokens", "validate_origins",
]

ORIGIN_KINDS = ("transcript", "person", "source")
FACT_KINDS = ("number", "quote", "name", "date", "claim")

# arch:deterministic — Unicode tokenization: word characters in any script.
_WORD = re.compile(r"\w+", re.UNICODE)
# arch:deterministic — a numeral: digits in any script, with the separators people write between them.
_NUMERAL = re.compile(r"\d[\d   ,.' ]*\d|\d", re.UNICODE)


class FactProblem(dict):
    """``{param, reason, detail}``; ``reason`` is a stable code the UI and
    the failure catalog translate."""


def tokens(text: str) -> list[str]:
    return [t.casefold() for t in _WORD.findall(unicodedata.normalize("NFKC", str(text or "")))]


def _ascii_digits(s: str) -> str:
    return "".join(str(unicodedata.decimal(ch)) if ch.isdigit() else ch for ch in s)


def _readings(raw: str) -> set[Decimal]:
    """Every value a written numeral can mean. ``1,500`` is 1500 or 1.5;
    ``3.5`` is 3.5 or 35; spaces and apostrophes only group thousands."""
    s = _ascii_digits(raw).replace(" ", " ").replace(" ", " ").replace(" ", " ")
    s = s.replace("'", "").replace(" ", "")
    out: set[Decimal] = set()
    candidates = {s.replace(",", "").replace(".", "")}
    for dec in (",", "."):
        other = "." if dec == "," else ","
        body = s.replace(other, "")
        if body.count(dec) == 1:
            candidates.add(body.replace(dec, "."))
        candidates.add(body.replace(dec, ""))
    for c in candidates:
        try:
            out.add(Decimal(c))
        except (InvalidOperation, ValueError):
            continue
    return out


def numbers_in(text: str) -> set[Decimal]:
    out: set[Decimal] = set()
    for raw in _NUMERAL.findall(unicodedata.normalize("NFKC", str(text or ""))):
        out |= _readings(raw.strip(" ,.'"))
    return out


def _value_numbers(value: Any) -> set[Decimal]:
    if isinstance(value, bool):
        return set()
    if isinstance(value, (int, float)):
        try:
            return {Decimal(str(value)).normalize()}
        except InvalidOperation:
            return set()
    return {n.normalize() for n in numbers_in(str(value))}


def _contains_run(hay: list[str], needle: list[str]) -> bool:
    if not needle:
        return True
    n = len(needle)
    return any(hay[i:i + n] == needle for i in range(len(hay) - n + 1))


def _text_of(value: Any) -> str:
    if isinstance(value, list):
        return " ".join(_text_of(v) for v in value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))  # a counter's 2000 reads "2000", not "2000.0"
    return str(value if value is not None else "")


def check_origin(kind: str, value: Any, passage: str) -> tuple[bool, str]:
    """``(ok, reason)``: does ``passage`` contain ``value`` as a fact of
    ``kind``? ``reason`` is empty when ok."""
    have = {n.normalize() for n in numbers_in(passage)}
    want = _value_numbers(value)
    if kind == "number":
        if not want:
            return False, "fact_not_a_number"
        return (True, "") if want & have else (False, "fact_number_not_in_words")
    # Every figure written in a text fact must be in the words as well.
    if want and not want <= have:
        return False, "fact_number_not_in_words"
    v, p = tokens(_text_of(value)), tokens(passage)
    if not v:
        return True, ""
    if kind == "quote":
        return (True, "") if _contains_run(p, v) else (False, "fact_quote_not_in_words")
    return (True, "") if set(v) <= set(p) else (False, "fact_words_not_in_passage")


def fact_params(spec: Any, params: dict[str, Any], *, numbers_in_any_text: bool = True) -> dict[str, str]:
    """``{param: fact kind}`` for the params of this overlay that state a
    fact: the ones the template marks, and (when the rulebook says so) any
    other text param whose value contains a figure."""
    out: dict[str, str] = {}
    rules = getattr(spec, "params", None) or {}
    for name, rule in rules.items():
        value = params.get(name)
        if value in (None, "", []):
            continue
        kind = str((rule or {}).get("fact") or "")
        if kind in FACT_KINDS:
            out[name] = kind
        elif numbers_in_any_text and (rule or {}).get("type") in ("text", "list") and numbers_in(_text_of(value)):
            out[name] = "number" if (rule or {}).get("type") == "text" and not tokens(
                re.sub(r"\d", "", _text_of(value))) else "claim"
    return out


def validate_origins(origins: Any, word_count: int) -> dict[str, dict[str, Any]]:
    """The schema check for an overlay's ``origins`` mapping. Raises
    ``ValueError`` naming the param."""
    if origins is None:
        return {}
    if not isinstance(origins, dict):
        raise ValueError("origins must be an object")
    out: dict[str, dict[str, Any]] = {}
    for param, origin in origins.items():
        if not isinstance(origin, dict) or origin.get("kind") not in ORIGIN_KINDS:
            raise ValueError(f"origin of {param}: kind must be one of {', '.join(ORIGIN_KINDS)}")
        kind = origin["kind"]
        if kind == "transcript":
            a, b = origin.get("start_word"), origin.get("end_word")
            if not (isinstance(a, int) and isinstance(b, int) and not isinstance(a, bool) and not isinstance(b, bool)
                    and 0 <= a <= b < word_count):
                raise ValueError(f"origin of {param}: needs 0 <= start_word <= end_word < {word_count}")
            out[str(param)] = {"kind": kind, "start_word": a, "end_word": b}
        elif kind == "source":
            ref = str(origin.get("ref") or "").strip()
            if not ref:
                raise ValueError(f"origin of {param}: a source needs a ref")
            out[str(param)] = {"kind": kind, "ref": ref[:500]}
        else:
            out[str(param)] = {"kind": kind}
    return out


def _quoted(passage: str) -> str:
    """The cited words inside a sentence: trailing punctuation dropped, so
    the sentence's own full stop is not doubled ("lives.”.")."""
    text = passage.rstrip()
    while text and unicodedata.category(text[-1]).startswith("P"):
        text = text[:-1].rstrip()
    return text


def _passage(words: list[dict[str, Any]], a: int, b: int) -> str:
    return " ".join(str(w.get("text") or "") for w in words[a:b + 1])


def origin_problems(overlay: dict[str, Any], spec: Any, words: list[dict[str, Any]], *,
                    numbers_in_any_text: bool = True) -> list[FactProblem]:
    """Every fact param of ``overlay`` with no origin, or whose transcript
    origin does not contain its value."""
    params = overlay.get("params") or {}
    origins = overlay.get("origins") or {}
    problems: list[FactProblem] = []
    for name, kind in fact_params(spec, params, numbers_in_any_text=numbers_in_any_text).items():
        origin = origins.get(name)
        if not isinstance(origin, dict):
            problems.append(FactProblem(param=name, kind=kind, reason="fact_no_origin",
                                        detail=f"“{_text_of(params.get(name))}” has no origin."))
            continue
        if origin.get("kind") != "transcript":
            continue
        a, b = int(origin.get("start_word", -1)), int(origin.get("end_word", -1))
        if not (0 <= a <= b < len(words)):
            problems.append(FactProblem(param=name, kind=kind, reason="fact_origin_out_of_range",
                                        detail=f"The words cited for “{_text_of(params.get(name))}” no longer exist."))
            continue
        passage = _passage(words, a, b)
        ok, reason = check_origin(kind, params.get(name), passage)
        if not ok:
            problems.append(FactProblem(param=name, kind=kind, reason=reason, passage=passage,
                                        detail=f"“{_text_of(params.get(name))}” is not in the cited words “{_quoted(passage)}”."))
    return problems
