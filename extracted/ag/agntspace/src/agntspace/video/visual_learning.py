"""Read-back of the person's overlay corrections (VID1-03 spec section 6, Rule 27).

Three things come back to the next visuals draft:

* **Suppressed pairs** for the recording's language: a template and text the
  person removed when the agent suggested it. One removal is enough
  (property b), and it suppresses that pair only, never the template.
  Restoring it later lifts the suppression (property f).
* **Refused words** in one project: the word ranges where the person removed
  a suggested overlay. ``propose_video_overlays`` refuses a new overlay that
  overlaps one, so "no visual here" holds even when the model ignores it.
  A restore lifts it for that range.
* **Examples**: the most recent removals, edits (before and after) and
  additions, so the agent sees what this person wants on screen.

Only ``user_override`` rows exist in ``video_overlay_corrections``; the
agent's own overlays are never read as evidence (property d).
"""

from __future__ import annotations

from typing import Any

__all__ = ["correction_examples", "effect_examples", "overlay_text", "refused_effect_ranges", "refused_ranges",
           "suppressed_pairs"]


def _norm(text: str) -> str:
    """Case-folded letters, digits and single spaces, in any script (Rule 11)."""
    out = "".join(ch if ch.isalnum() else " " for ch in str(text).casefold())
    return " ".join(out.split())


_ON_SCREEN_TYPES = ("text", "list")  # arch:deterministic — the template param types that are words on screen


def overlay_text(params: dict[str, Any] | None, spec: Any = None) -> str:
    """The words an overlay puts on screen, from its params in key order:
    text and list params (a choice such as a position is not on screen). With
    no ``spec`` (a template that no longer exists) every string counts."""
    rules = getattr(spec, "params", None) or {}
    parts: list[str] = []
    for key in sorted(params or {}):
        if rules and str((rules.get(key) or {}).get("type", "text")) not in _ON_SCREEN_TYPES:
            continue
        value = (params or {})[key]
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            parts.extend(str(v) for v in value if isinstance(v, str))
    return " ".join(p.strip() for p in parts if p.strip())


def pair_key(template: str, text: str) -> tuple[str, str]:
    return str(template), _norm(text)


async def suppressed_pairs(store: Any, language: str) -> set[tuple[str, str]]:
    rows = await store.overlay_corrections(language=language)
    suppressed: set[tuple[str, str]] = set()
    for row in reversed(rows):  # oldest first, so the latest action on a pair wins
        key = pair_key(row["template"], row["text"])
        if row["action"] == "removed":
            suppressed.add(key)
        elif row["action"] == "restored":
            suppressed.discard(key)
    return suppressed


async def refused_ranges(store: Any, pid: str) -> list[tuple[int, int]]:
    """Inclusive word ranges in ``pid`` where the person said "no visual"."""
    rows = await store.overlay_corrections(pid=pid)
    ranges: dict[tuple[int, int], bool] = {}
    for row in reversed(rows):
        a, b = row.get("start_word"), row.get("end_word")
        if not isinstance(a, int) or not isinstance(b, int):
            continue
        if row["action"] == "removed":
            ranges[(a, b)] = True
        elif row["action"] == "restored":
            ranges.pop((a, b), None)
    return sorted(ranges)


async def correction_examples(store: Any, language: str, limit: int) -> list[dict[str, Any]]:
    """Recent removals, edits and additions, newest first, at most ``limit``.
    A removal that was later restored is not an example."""
    rows = await store.overlay_corrections(language=language)
    still_removed = await suppressed_pairs(store, language)
    out: list[dict[str, Any]] = []
    seen_removed: set[tuple[str, str]] = set()
    for row in rows:
        if row["action"] == "restored":
            continue
        if row["action"] == "removed":
            key = pair_key(row["template"], row["text"])
            if key not in still_removed or key in seen_removed:
                continue
            seen_removed.add(key)
        example = {"action": row["action"], "template": row["template"], "text": row["text"], "words": row["words"]}
        if row["action"] == "edited":
            example["before"], example["after"] = row["before"], row["after"]
        out.append(example)
        if len(out) >= limit:
            break
    return out


async def refused_effect_ranges(store: Any, pid: str) -> list[tuple[str, int, int]]:
    """``(type, start_word, end_word)`` in ``pid`` where the person removed a
    suggested effect of that type (or a ``camera_full`` layout): the next
    proposal of that type overlapping those words is refused. A restore lifts
    it (VID1-16 spec 9; only ``user_override`` rows exist, Rule 27d)."""
    rows = await store.effect_corrections(pid=pid)
    ranges: dict[tuple[str, int, int], bool] = {}
    for row in reversed(rows):
        key = (str(row["type"]), int(row["start_word"]), int(row["end_word"]))
        if row["action"] == "removed":
            ranges[key] = True
        elif row["action"] == "restored":
            ranges.pop(key, None)
    return sorted(ranges)


async def effect_examples(store: Any, language: str, limit: int) -> list[dict[str, Any]]:
    """Recent effect corrections (removed, edited with before and after,
    added), newest first, at most ``limit``; a removal later restored is not
    an example."""
    rows = await store.effect_corrections(language=language)
    restored = {(r["project"], r["type"], r["start_word"], r["end_word"]) for r in rows if r["action"] == "restored"}
    out: list[dict[str, Any]] = []
    for row in rows:
        if row["action"] == "restored":
            continue
        if row["action"] == "removed" and (row["project"], row["type"], row["start_word"], row["end_word"]) in restored:
            continue
        example = {"action": row["action"], "type": row["type"], "words": row["words"]}
        if row["action"] == "edited":
            example["before"], example["after"] = row["before"], row["after"]
        out.append(example)
        if len(out) >= limit:
            break
    return out
