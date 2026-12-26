"""Settings that differ between runs: each run's `config` flattened to full paths, `optim.lr` beside `optim.lr`."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from itertools import combinations
from typing import Any

from .compared import ComparedRow, ComparedRun, is_all_same

NOT_SET = "not set"
NONE_RECORDED = "no settings recorded"
#: A setting that is one value in this run and a group of settings in another.
IS_GROUP = "a group of settings"
#: What the server stores in place of a secret.
_HIDDEN = re.compile(r"<redacted(?::[^<>]*)?>")

_Path = tuple[Any, ...]


@dataclass(frozen=True)
class SettingsComparison:
    different: list[ComparedRow]
    #: Settings with one value in every run that recorded settings. None: fewer than two runs recorded settings.
    same_count: int | None
    #: Settings whose value is hidden, so nothing can say whether they differ.
    hidden: list[str]


def compare_settings(runs: list[ComparedRun]) -> tuple[SettingsComparison, list[str]]:
    """The settings that differ, and what could not be compared, in words."""
    found = [_flatten(run.fields.get("config")) for run in runs]
    notes = [f"{run.label} has no settings recorded: the settings compared are the other runs'." for run, settings in zip(runs, found) if not settings]
    if sum(1 for settings in found if settings) < 2:
        return SettingsComparison([], None, []), notes
    groups = [{path[:end] for path in settings for end in range(1, len(path))} for settings in found]
    different, same_count, hidden = [], 0, []
    for path in sorted({path for settings in found for path in settings}, key=render_path):
        known = [settings[path] for settings in found if path in settings]
        is_everywhere = all(path in settings for settings in found if settings)
        if is_everywhere and _is_unknowable(known):
            hidden.append(render_path(path))
        elif is_everywhere and is_all_same(known):
            same_count += 1
        else:
            missing = {run.label: IS_GROUP if path in group else NOT_SET if settings else NONE_RECORDED
                       for run, settings, group in zip(runs, found, groups) if path not in settings}
            different.append(ComparedRow(render_path(path), [settings.get(path) for settings in found], missing, False))
    if hidden:
        notes.append(f"Hidden settings, not compared ({len(hidden)}): {', '.join(hidden[:10])}"
                     f"{', ...' if len(hidden) > 10 else ''}.")
    return SettingsComparison(different, same_count, hidden), notes


def _flatten(value: Any, path: _Path = ()) -> dict[_Path, Any]:
    """Each value by its full path. A list of plain values is one value; one holding groups is walked by position."""
    if isinstance(value, dict) and value:
        items = [(str(key), item) for key, item in value.items()]
    elif isinstance(value, list) and any(isinstance(item, (dict, list)) for item in value):
        items = list(enumerate(value))
    else:
        return {path: value} if path else {}
    found: dict[_Path, Any] = {}
    for key, item in items:
        found.update(_flatten(item, (*path, key)))
    return found


def render_path(path: _Path) -> str:
    """`optim.groups[0].lr`; a key that holds a dot is quoted, so two paths never read the same."""
    text = ""
    for key in path:
        if isinstance(key, int):
            text += f"[{key}]"
        else:
            text += ("." if text else "") + (quote_key(key) if not key or re.search(r'[.\[\]"]', key) else key)
    return text


def quote_key(key: str) -> str:
    """`key` in quotes, a quote inside it escaped, so no two keys print alike."""
    return json.dumps(key, ensure_ascii=False)


def _is_unknowable(values: list[Any]) -> bool:
    """Whether something hidden, in a value or in a list's item, keeps these from being called the same or different.
    Shown parts that differ still prove a difference."""
    return any(_HIDDEN.search(str(value)) for value in values) and all(
        _can_be_same(one, two) for one, two in combinations(values, 2))


def _can_be_same(one: Any, two: Any) -> bool:
    """Whether the two could be one value, a hidden part standing for any text."""
    if isinstance(one, list) and isinstance(two, list):
        return len(one) == len(two) and all(_can_be_same(*pair) for pair in zip(one, two))
    if is_all_same([one, two]) or any(_HIDDEN.fullmatch(str(value)) for value in (one, two)):
        return True
    if not (isinstance(one, str) and isinstance(two, str)) or not (_HIDDEN.search(one) or _HIDDEN.search(two)):
        return False
    shown, other = _HIDDEN.split(one), _HIDDEN.split(two)
    if len(shown) == len(other) and (shown[0], shown[-1]) == (other[0], other[-1]):
        return shown == other  # hidden in the same places: every shown part has its twin
    return all(mine.startswith(theirs) or theirs.startswith(mine) for mine, theirs in (
        (shown[0], other[0]), (shown[-1][::-1], other[-1][::-1]))) and _has_parts(one, other) and _has_parts(two, shown)


def _has_parts(text: str, parts: list[str]) -> bool:
    """Whether `text` holds what the other value shows between its hidden parts, in order; unknown (True) when `text`
    hides something itself."""
    if _HIDDEN.search(text):
        return True
    at = len(parts[0])
    for part in parts[1:-1]:
        at = text.find(part, at)
        if at < 0:
            return False
        at += len(part)
    return at + len(parts[-1]) <= len(text)
