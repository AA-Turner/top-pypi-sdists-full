"""
How a setting is described, and how a lineage or a DNA may make it stricter. Pure: no reading, no clock, so a workflow may
call it. The description format and the levels: guardianhub.agents.agent_settings, which reads a tenant's values.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Iterable, List, Optional, Tuple

WAYS = ("lower", "higher", "fewer", "more", "off", "on", "pick", "fixed")
TIGHTER = "tighter"
LEVELS = ("lineage", "dna")                     # kept beside the base, the widest first
_MISSING = object()


# ---------------------------------------------------------------- what the schema says

def describe(schema: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """{"intake.channels_per_run": its property} for every setting. Raises on one that cannot be used as written."""
    out: Dict[str, Dict[str, Any]] = {}

    def walk(node: Dict[str, Any], prefix: str) -> None:
        for name, prop in (node.get("properties") or {}).items():
            path = f"{prefix}{name}"
            if not prefix and name == TIGHTER:
                raise ValueError(f"a setting cannot be called {TIGHTER}")
            way = prop.get("x-tighten")
            if way is None and prop.get("type") == "object" and prop.get("properties"):
                walk(prop, f"{path}.")
                continue
            if way not in WAYS:
                raise ValueError(f"{path}: x-tighten must be one of {', '.join(WAYS)}")
            if "default" not in prop:
                raise ValueError(f"{path}: a setting needs a default")
            kind = prop.get("type")
            fits = {"lower": kind in ("number", "integer"),
                    "higher": kind in ("number", "integer") or bool(prop.get("enum")),
                    "fewer": kind == "array", "more": kind == "array", "off": kind == "boolean", "on": kind == "boolean",
                    "pick": bool(prop.get("enum")), "fixed": True}[way]
            if not fits:
                raise ValueError(f"{path}: x-tighten {way} does not fit its type")
            if prop["default"] is not None and problem(prop, prop["default"]):
                raise ValueError(f"{path}: default {problem(prop, prop['default'])}")
            out[path] = prop
    walk(schema, "")
    return out


def problem(prop: Dict[str, Any], value: Any) -> Optional[str]:
    """What is wrong with a value for this setting, in words; None when it fits."""
    kind = prop.get("type")
    if prop.get("enum"):
        return None if value in prop["enum"] else f"must be one of {', '.join(map(str, prop['enum']))}"
    number = isinstance(value, (int, float)) and not isinstance(value, bool) and value == value
    if kind == "integer" and not (number and float(value).is_integer()):
        return "must be a whole number"
    if kind == "number" and not number:
        return "must be a number"
    if kind in ("integer", "number"):
        if prop.get("minimum") is not None and value < prop["minimum"]:
            return f"must be at least {prop['minimum']}"
        if prop.get("maximum") is not None and value > prop["maximum"]:
            return f"must be at most {prop['maximum']}"
    expected = {"boolean": (bool, "yes or no"), "string": (str, "text"), "array": (list, "a list"),
                "object": (dict, "a group of values")}.get(kind or "")
    if expected and not isinstance(value, expected[0]):
        return f"must be {expected[1]}"
    allowed = (prop.get("items") or {}).get("enum") if kind == "array" else None
    if allowed:
        unknown = [v for v in value if v not in allowed]
        if unknown:
            return f"does not know {', '.join(map(str, unknown))}"
    return None


# ---------------------------------------------------------------- tightening

def tighten(prop: Dict[str, Any], current: Any, value: Any) -> Tuple[Any, bool]:
    """(what holds now, whether `value` was taken fully). The strictest wins; `pick` takes the new value."""
    way = prop.get("x-tighten")
    if way == "fixed":
        return current, value == current
    if way == "pick":
        return value, True
    if way == "off":
        return bool(current) and bool(value), not value or bool(current)
    if way == "on":
        return bool(current) or bool(value), bool(value) or not current
    if way == "fewer":
        return [v for v in current or [] if v in value], all(v in (current or []) for v in value)
    if way == "more":
        have = list(current or [])
        return have + [v for i, v in enumerate(value) if v not in have and v not in value[:i]], True
    if prop.get("enum"):
        rank = prop["enum"].index
        ok = current not in prop["enum"] or rank(value) >= rank(current)
        return (value if ok else current), ok
    if prop.get("x-zero-is-none"):
        if not value:                           # "no limit" is never stricter than a limit
            return current, not current
        if not current:
            return value, True
    if current is None:
        return value, True
    ok = value <= current if way == "lower" else value >= current
    return (value if ok else current), ok


def resolve(schema: Dict[str, Any], config: Optional[Dict[str, Any]] = None, *, lineage: Optional[str] = None,
            dna: Optional[str] = None, limits: Iterable[Tuple[str, Dict[str, Any]]] = ()) -> Dict[str, Any]:
    """The settings in force, without reading anything (see agent_settings). `limits`: further levels that may
    only tighten, such as the purpose, the widest first: [(name, {path: value})]. They come before lineage and DNA."""
    config = config if isinstance(config, dict) else {}
    described = describe(schema)
    values, sources, ignored = {}, {}, []
    for path, prop in described.items():
        value, sources[path] = copy.deepcopy(prop["default"]), "default"
        set_to = _get(config, path)
        if set_to is not _MISSING and set_to is not None:
            why = problem(prop, set_to)
            if why:
                ignored.append({"setting": path, "level": "base", "why": why})
            else:
                value = copy.deepcopy(set_to)
                sources[path] = "base" if set_to != prop["default"] else "default"
        values[path] = value
    beside = config.get(TIGHTER) if isinstance(config.get(TIGHTER), dict) else {}
    keys = {"lineage": lineage, "dna": dna}
    levels = [*limits, *((level, (beside.get(level) or {}).get(keys[level])) for level in LEVELS if keys[level])]
    for level, wanted in levels:
        for path, value in (wanted if isinstance(wanted, dict) else {}).items():
            prop = described.get(path)
            why = "there is no such setting" if prop is None else problem(prop, value)
            if why is None:
                now, taken = tighten(prop, values[path], copy.deepcopy(value))
                if now != values[path]:
                    values[path], sources[path] = now, level
                if not taken:
                    why = "it is set for all work only" if prop["x-tighten"] == "fixed" else "a stricter value holds already"
            if why:
                ignored.append({"setting": path, "level": level, "why": why})
    return {"settings": _nest(values), "sources": sources, "ignored": ignored}


# ---------------------------------------------------------------- before saving

def check_base(schema: Dict[str, Any], config: Dict[str, Any], platform: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
    """What is wrong with a base an administrator wants to save: [{setting, why}]. `platform`: the platform's defaults,
    for settings marked as a ceiling."""
    described, out = describe(schema), []
    for path in _leaves({k: v for k, v in config.items() if k != TIGHTER}, described):
        if path not in described:
            out.append({"setting": path, "why": "there is no such setting"})
            continue
        prop, value = described[path], _get(config, path)
        why = problem(prop, value) if value is not None else None
        if not why and value is not None and prop.get("x-ceiling"):
            top = _get(platform or {}, path)
            top = prop["default"] if top is _MISSING or top is None else top
            if not tighten(prop, top, value)[1]:
                why = f"the platform allows no more than {_say(top)}"
        if why:
            out.append({"setting": path, "why": why})
    return out


def check_tighter(schema: Dict[str, Any], config: Dict[str, Any], values: Dict[str, Any], *,
                  lineage: Optional[str] = None) -> List[Dict[str, str]]:
    """What is wrong with stricter values someone wants to save for a lineage, or for a DNA (then `lineage` is the DNA's:
    its values hold too). Refused with the value that holds, so the person knows what to choose instead."""
    described, held, out = describe(schema), resolve(schema, config, lineage=lineage), []
    for path, value in values.items():
        prop = described.get(path)
        why = "there is no such setting" if prop is None else problem(prop, value)
        if why is None:
            now = _get(held["settings"], path)
            if prop["x-tighten"] == "fixed":
                why = "it can only be set for all work"
            elif not tighten(prop, now, value)[1]:
                why = f"it can only be stricter than {_say(now)}, set by the {held['sources'][path]}"
        if why:
            out.append({"setting": path, "why": why})
    return out


# ---------------------------------------------------------------- small helpers

def _get(tree: Any, path: str) -> Any:
    for part in path.split("."):
        if not isinstance(tree, dict) or part not in tree:
            return _MISSING
        tree = tree[part]
    return tree


def _nest(flat: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for path, value in flat.items():
        *parents, last = path.split(".")
        node = out
        for p in parents:
            node = node.setdefault(p, {})
        node[last] = value
    return out


def _leaves(tree: Dict[str, Any], described: Dict[str, Any], prefix: str = "") -> Iterable[str]:
    for name, value in tree.items():
        path = f"{prefix}{name}"
        if path not in described and isinstance(value, dict) and any(p.startswith(f"{path}.") for p in described):
            yield from _leaves(value, described, f"{path}.")
        else:
            yield path


def _say(value: Any) -> str:
    if isinstance(value, bool):
        return "on" if value else "off"
    return ", ".join(map(str, value)) if isinstance(value, list) else str(value)


def defaults(schema: Dict[str, Any]) -> Dict[str, Any]:
    return _nest({path: copy.deepcopy(prop["default"]) for path, prop in describe(schema).items()})
