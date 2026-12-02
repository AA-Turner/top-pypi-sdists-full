"""Gap signals grouped by what they mean.

A gap signal is a predicate name an extraction wrote that the ontology does
not define. Measured on the owner's vault (2026-11-10): 399 different names
were pending and none had been seen five times, so the gap detector, which
proposes at five, had never fired. The names were not 399 gaps. Many were the
same relationship written several ways (``manufactured_by`` / ``made_by``),
and some were another wording of a predicate that already exists
(``is_part_of`` for ``part_of``).

This module puts the names that mean the same thing together and says which
existing predicate a group looks like another name for. It SUGGESTS only:
nothing here changes the ontology (which of two wordings is right, and
whether two things are one relationship, is the user's call).

Two stages, both driven by the gap-detect skill's ``grouping:`` config:

1. Wording: a name with a leading helper word removed (``is_part_of`` →
   ``part_of``) is compared with the defined predicates and with other
   signals. Needs nothing but the names.
2. Meaning: embedding similarity, when vectors are supplied. Signals join a
   group by similarity to the group's most frequent member (never by a chain
   of neighbours: with single linkage at 0.8 the measured signals collapsed
   into one group of 55).

The engine is pure: names, counts, vectors and config in; groups out.
"""

from __future__ import annotations

import math
import operator
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

_CATCH_ALL = "related_to"


def _dot(u: Sequence[float], v: Sequence[float]) -> float:
    sumprod = getattr(math, "sumprod", None)  # C speed on Python 3.12+
    if sumprod is not None:
        return float(sumprod(u, v))
    return float(sum(map(operator.mul, u, v)))


def unit(vector: Iterable[float]) -> list[float]:
    """The vector scaled to length 1, so a dot product is the cosine."""
    values = [float(x) for x in vector]
    norm = math.sqrt(_dot(values, values)) or 1.0
    return [x / norm for x in values]


def words(name: str) -> str:
    """A predicate name as the phrase it stands for (what gets embedded)."""
    return str(name).replace("_", " ").strip()


def normal_form(name: str, leading_words: Sequence[str]) -> str:
    """``name`` without leading helper words (longest listed match first,
    repeatedly). Never returns an empty name."""
    current = str(name).strip().lower()
    prefixes = sorted({str(w).strip().lower() for w in leading_words if str(w).strip()}, key=len, reverse=True)
    changed = True
    while changed:
        changed = False
        for word in prefixes:
            head = word + "_"
            if current.startswith(head) and len(current) > len(head):
                current = current[len(head):]
                changed = True
                break
    return current


def definition_texts(definitions: Mapping[str, str]) -> dict[str, list[str]]:
    """The texts a defined predicate is compared by: its name as a phrase,
    and the name with its description when it has one."""
    out: dict[str, list[str]] = {}
    for name, description in definitions.items():
        if name == _CATCH_ALL:
            continue
        texts = [words(name)]
        if description and description.strip():
            texts.append(f"{words(name)}: {description.strip()}")
        out[name] = texts
    return out


def texts_to_embed(signal_names: Iterable[str], definitions: Mapping[str, str]) -> list[str]:
    """Every text ``group_signals`` will look up in ``vectors``, once each."""
    seen: dict[str, None] = {}
    for name in signal_names:
        seen.setdefault(words(name), None)
    for texts in definition_texts(definitions).values():
        for text in texts:
            seen.setdefault(text, None)
    return list(seen)


def _threshold(config: Mapping[str, Any], key: str) -> float | None:
    """A similarity threshold from config. None (stage off) unless it is a
    number in (0, 1]: the engine has no opinion of its own on what counts
    as the same meaning."""
    value = config.get(key)
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if 0.0 < float(value) <= 1.0 else None


def group_signals(
    signals: Sequence[Mapping[str, Any]],
    *,
    definitions: Mapping[str, str],
    aliases: Mapping[str, str] | None = None,
    config: Mapping[str, Any] | None = None,
    vectors: Mapping[str, Sequence[float]] | None = None,
) -> dict:
    """Group ``signals`` (``{predicate, count, ...}`` rows) by meaning.

    ``definitions`` maps each defined predicate to its description;
    ``aliases`` maps another name to the predicate it stands for;
    ``vectors`` maps a text from :func:`texts_to_embed` to its UNIT vector
    (omit it, or leave texts out, and those comparisons are simply not made).

    Returns ``{groups, counts, by}``. Every signal is in exactly one group;
    a group of one is a signal nothing else resembled. ``counts.signals`` is
    the number of signals given, whatever was grouped (Rule 20).
    """
    cfg = dict(config or {})
    aliases = dict(aliases or {})
    vectors = vectors or {}
    leading = cfg.get("leading_words") if isinstance(cfg.get("leading_words"), list) else []
    alias_min = _threshold(cfg, "alias_similarity")
    group_min = _threshold(cfg, "group_similarity")
    by_meaning = bool(vectors) and (alias_min is not None or group_min is not None)

    defined = {name for name in definitions if name != _CATCH_ALL}
    def_vectors: list[tuple[str, Sequence[float]]] = [
        (name, vectors[text])
        for name, texts in definition_texts(definitions).items()
        for text in texts
        if text in vectors
    ]

    rows = sorted(
        (dict(s) for s in signals if str(s.get("predicate") or "").strip()),
        key=lambda s: (-int(s.get("count") or 0), str(s["predicate"])),
    )

    def alias_for(name: str) -> dict | None:
        form = normal_form(name, leading)
        if form != name:
            target = form if form in defined else aliases.get(form)
            if target and target in defined:
                return {"predicate": target, "method": "wording", "similarity": None}
        if alias_min is None or not def_vectors:
            return None
        vec = vectors.get(words(name))
        if vec is None:
            return None
        best_name, best = "", -1.0
        for target, target_vec in def_vectors:
            score = _dot(vec, target_vec)
            if score > best:
                best_name, best = target, score
        if best >= alias_min:
            return {"predicate": best_name, "method": "meaning", "similarity": round(best, 2)}
        return None

    groups: list[dict] = []
    for row in rows:
        name = str(row["predicate"])
        form = normal_form(name, leading)
        vec = vectors.get(words(name))
        suggestion = alias_for(name)
        home = None
        for group in groups:
            same_target = (
                suggestion is not None and group["_alias"] is not None
                and suggestion["predicate"] == group["_alias"]["predicate"]
            )
            same_wording = form == group["_form"]
            same_meaning = (
                group_min is not None and vec is not None and group["_vec"] is not None
                and _dot(vec, group["_vec"]) >= group_min
            )
            if same_target or same_wording or same_meaning:
                home = group
                break
        member = {"predicate": name, "count": int(row.get("count") or 0)}
        for key in ("stored_facts", "first_seen", "last_seen"):
            if row.get(key) is not None:
                member[key] = row[key]
        if home is None:
            groups.append({"key": name, "members": [member], "_form": form, "_vec": vec, "_alias": suggestion})
        else:
            home["members"].append(member)
            if home["_alias"] is None and suggestion is not None:
                home["_alias"] = suggestion

    out: list[dict] = []
    for group in groups:
        members = group["members"]
        entry: dict[str, Any] = {
            "key": group["key"],
            "members": members,
            "count": sum(m["count"] for m in members),
            "alias_of": group["_alias"],
        }
        if any("stored_facts" in m for m in members):
            entry["stored_facts"] = sum(int(m.get("stored_facts") or 0) for m in members)
        out.append(entry)
    out.sort(key=lambda g: (-g["count"], g["key"]))

    return {
        "groups": out,
        "by": "meaning" if by_meaning else "wording",
        "counts": {
            "signals": len(rows),
            "groups": len(out),
            "grouped": sum(1 for g in out if len(g["members"]) > 1),
            "likely_aliases": sum(1 for g in out if g["alias_of"] is not None),
        },
    }
