"""Which data each run used, and which version of it (`inputs` of a run's reproduce record)."""

from __future__ import annotations

import re
from itertools import combinations
from typing import Any

from .compared import ComparedRow, ComparedRun, is_all_same

NOT_USED = "not used"
#: The run names data Probe could not find, which may be this.
NOT_FOUND = "not known to be used"
NONE_RECORDED = "not recorded"
USED = "used"
NO_VERSION = "no version recorded"
#: `git:host/repo@release/v2` and `git:host/team@org/repo` read alike: what follows the @ may be a version or a path.
#: The server says which when the version is stored apart (`target_name`, `target_version`); an older one never does.
UNCLEAR_VERSION = "not clear which version"
#: `dataset:c4@3`: the name and version of a text sent in one piece, by the first that fits. After a git `host/org/repo`
#: or a Hugging Face name, all that follows the @ is the revision (`release/v2`, `refs/pr/42`); elsewhere an @ before a
#: slash is part of a path.
_VERSIONED = (re.compile(r"(source:git:[^/@]+/[^/@]+/[^@]*[^/@])@(.+)"), re.compile(r"(source:hf:[^@]+)@(.+)"),
              re.compile(r"((?:dataset|source):.+)@([^@/:]+)"))
#: Kinds one name can hold several versions of; a checkpoint or file is named by its own id.
_HAS_VERSIONS = ("dataset:", "source:")
#: Uses that cannot come to mean other bytes: a dataset's or file's version, a commit or hash. A branch or tag can, even
#: one named `123`; so can a file named without its version.
_FIXED = re.compile(r"dataset:.+@\d+|artifact_version:.+|source:.+@(?:[0-9a-f]{40}|[0-9a-f]{64})")
#: A training job saves over a checkpoint and its id stays: the link holds the save used (server: `_checkpoint_pin`).
_CHECKPOINT = "checkpoint:"
_SAVE_HASHES = ("content_hash", "fingerprint")
_VERIFIED_PIN = "verified"
_MAY_MOVE = "not known to be a fixed version"
_SAVE_UNKNOWN = "which save of the checkpoint is not fully recorded"
#: Pins that name data without fixing its bytes (server: `PinWord`).
_LOOSE_PINS = {"label": "named by a label that can move", "moving": "no version was fixed"}


def compare_data(runs: list[ComparedRun]) -> tuple[list[ComparedRow], list[str]]:
    """One row per dataset, source, checkpoint or file, and what is not known, in words."""
    # A text sent in one piece for any run is read as one for all: how a use was stored must not read as a difference.
    whole = {str(item.get("target")) for run in runs for item in _list_dicts(run.record, "inputs") if not _get_sent_split(item)}
    used = [_list_used(run, whole) for run in runs]
    notes = [f"No record of which data {run.label} used." for run, data in zip(runs, used) if not data]
    for run in runs:
        lines = [str(line.get("path") or line.get("value")) for line in _list_dicts(run.get_dict("launch"), "inputs_unresolved")]
        if lines:
            notes.append(f"{run.label} names data Probe could not find: {', '.join(lines[:10])}"
                         f"{', ...' if len(lines) > 10 else ''}.")
    rows = [_build_row(name, runs, used) for name in sorted({name for data in used for name in data})]
    return rows, notes


def _get_sent_split(item: dict[str, Any]) -> tuple[str, str] | None:
    name, version = item.get("target_name"), item.get("target_version")
    return (str(name), str(version)) if name and version else None


def _list_used(run: ComparedRun, whole: set[str]) -> dict[str, list[dict[str, Any]]]:
    """The run's inputs by name, the version taken off; the texts in `whole` by what they read like."""
    found: dict[str, list[dict[str, Any]]] = {}
    saves = {f"{_CHECKPOINT}{edge.get('target_id')}": (edge.get("meta") or {}).get("pinned")
             for edge in _list_dicts(run.record, "relations") if edge.get("relation") == "consumes"}
    for item in _list_dicts(run.record, "inputs"):
        target = str(item.get("target") or "")
        split = (_get_sent_split(item) if target not in whole else None) or next(
            (match.groups() for form in _VERSIONED if (match := form.fullmatch(target))), None)
        unsplit = USED if not target.startswith(_HAS_VERSIONS) else UNCLEAR_VERSION if "@" in target else NO_VERSION
        name, version = split or (target, unsplit)
        save = saves.get(target) or {}
        if target:
            found.setdefault(name, []).append({**item, "version": _describe_save(save) or version, "save": save})
    return found


def _build_row(name: str, runs: list[ComparedRun], used: list[dict[str, list[dict[str, Any]]]]) -> ComparedRow:
    values = [", ".join(sorted({_describe_use(item) for item in data[name]})) if name in data else None for data in used]
    is_partial = [bool(_list_dicts(run.get_dict("launch"), "inputs_unresolved")) for run in runs]
    missing = {run.label: NONE_RECORDED if not data else NOT_FOUND if partial else NOT_USED
               for run, data, partial in zip(runs, used, is_partial) if name not in data}
    items = [item for data in used for item in data.get(name, [])]
    doubts = sorted({doubt for item in items if (doubt := _find_doubt(item))})
    if NOT_USED in missing.values():
        is_same = False
    elif name.startswith(_CHECKPOINT):
        is_same = _find_same_save(items)
        doubts += [_SAVE_UNKNOWN] if is_same is None else []
    else:
        is_same = is_all_same([value for value in values if value is not None])
    if is_same and (doubts or missing):
        is_same = None
    return ComparedRow(name, values, missing, is_same, "; ".join(doubts) or None)


def _find_same_save(uses: list[dict[str, Any]]) -> bool | None:
    """Whether every use is of one save, in one role. Any two that differ prove a difference, whatever a third lacks."""
    found = {_is_same_save(one["save"], two["save"]) for one, two in combinations(uses, 2)}
    if False in found or not is_all_same([sorted(map(str, use.get("roles") or [])) for use in uses]):
        return False
    return None if None in found else True


def _is_same_save(one: dict[str, Any], two: dict[str, Any]) -> bool | None:
    """By step and by the file's hash or fingerprint, as the server's `same_save`. A step only one recorded is no
    difference: one hash is one file. None: too little recorded."""
    pairs = [(one[kind], two[kind]) for kind in ("step", *_SAVE_HASHES) if None not in (one.get(kind), two.get(kind))]
    if any(mine != theirs for mine, theirs in pairs):
        return False
    return True if any(one.get(kind) and two.get(kind) for kind in _SAVE_HASHES) else None


def _describe_save(save: dict[str, Any]) -> str:
    """`step 200, content hash 9f86...`, whole: cut short, two fingerprints (size, time, file ends) could read the same."""
    return ", ".join(f"{kind.replace('_', ' ')} {save[kind]}" for kind in ("step", *_SAVE_HASHES) if save.get(kind) is not None)


def _find_doubt(item: dict[str, Any]) -> str | None:
    """Why two runs naming this may still have read different bytes; None when they cannot have."""
    if item.get("pin") in _LOOSE_PINS:
        return _LOOSE_PINS[item["pin"]]
    target = str(item["target"])
    is_fixed = item.get("pin") == _VERIFIED_PIN or target.startswith(_CHECKPOINT) or _FIXED.fullmatch(target)
    return None if is_fixed else _MAY_MOVE  # a checkpoint's saves are compared by themselves


def _describe_use(item: dict[str, Any]) -> str:
    """`3 (train)`: the version and what it was used for, so two versions with their roles swapped never read the same."""
    roles = ", ".join(sorted(str(role) for role in item.get("roles") or []))
    return f"{item['version']} ({roles})" if roles else item["version"]


def _list_dicts(found: dict[str, Any], key: str) -> list[dict[str, Any]]:
    items = found.get(key)
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []
