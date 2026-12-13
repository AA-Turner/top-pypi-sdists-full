"""A coords/labels map stored within its limits, never refused (closing leftovers item 1, D4, D6). The server fits every
write and read filter with it; the SDK fits a byte copy (`agent/src/probe/foundation/coordinates/coordinates.py`) once,
at its last merge before a send. Deterministic and idempotent: `fit(fit(x)) == fit(x)`. Stdlib only."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping
from enum import Enum
from typing import Any, NamedTuple

#: At most this many coords: they are series identity, and the identity index bounds them.
MAX_COORDS = 8
#: At most this many labels on one point or file.
MAX_LABELS = 32
#: The longest key or text value, in characters.
MAX_TEXT_CHARS = 256
#: The one entry that holds the keys past a map's limit: their pairs as text plus one fingerprint.
FOLD_KEY = "_more"
#: A label whose key is also a coord, with a different value, is stored under `<key>.label` (D4).
MOVED_SUFFIX = ".label"
#: Between a changed value's readable start and its fingerprint.
MARK = "…#"
DIGEST_CHARS = 32
#: How much of the readable start a changed value keeps: 222, so the whole is MAX_TEXT_CHARS.
PREFIX_CHARS = MAX_TEXT_CHARS - len(MARK) - DIGEST_CHARS

_INT64 = 2**63
_NESTED = (Mapping, list, tuple, set, frozenset)


class FitReason(str, Enum):
    """Why a key or value is stored other than as sent."""

    LONG_TEXT = "long_text"  # a key or text value past MAX_TEXT_CHARS
    UNSTORABLE_TEXT = "unstorable_text"  # a NUL or a lone surrogate, which no store takes
    NOT_TEXT_KEY = "not_text_key"
    NESTED = "nested"  # a dict, list, tuple or set: stored as its JSON text
    NOT_FINITE = "not_finite"  # NaN or an infinity
    BIG_INT = "big_int"  # an int outside int64
    FOLDED = "folded"  # past the map's key limit: into FOLD_KEY
    MOVED = "moved"  # a label sharing a coord's key, with another value: to `<key>.label`
    MOVED_FOLDED = "moved_folded"  # such a label when `<key>.label` is taken or past the limit: into the fold key


class CoordinateChange(NamedTuple):
    """One key the fit stored other than as sent: ``key`` as sent (as text), ``stored_key`` where it is now."""

    map_name: str  # "coords" or "labels"
    key: str
    reason: FitReason
    stored_key: str
    size: int = 0  # the sent text's length, for LONG_TEXT


class FittedCoordinate(NamedTuple):
    """The maps as stored and what changed; a map nothing changed in is the object that was sent."""

    coords: dict[str, Any]
    labels: dict[str, Any]
    changes: tuple[CoordinateChange, ...]


def fit_coordinate(coords: Any, labels: Any) -> FittedCoordinate:
    """``coords`` and ``labels`` within their limits. A missing or non-mapping map is ``{}``; a None value is the absent
    key. Coords are fitted first and keep every key they share with labels (D4)."""
    if (
        type(coords) is dict
        and type(labels) is dict
        and len(coords) <= MAX_COORDS
        and len(labels) <= MAX_LABELS
        and _is_kept_map(coords)
        and _is_kept_map(labels)
        and (not coords or not labels or coords.keys().isdisjoint(labels))
    ):
        return FittedCoordinate(coords, labels, ())  # the no-copy fast path: nearly every write (R4)
    changes: list = []
    fitted_coords = _fold(_fit_entries(coords, "coords", changes), MAX_COORDS, FOLD_KEY, "coords", changes)
    fitted_labels, forced = _move_shared_keys(fitted_coords, _fit_entries(labels, "labels", changes), changes)
    fold_key = _get_free_key(FOLD_KEY, fitted_coords)
    fitted_labels = _fold(fitted_labels, MAX_LABELS, fold_key, "labels", changes, forced)
    return FittedCoordinate(fitted_coords, fitted_labels, tuple(_mark_folded_moves(changes, forced)))


def fit_flat_map(value: Any, *, max_keys: int = MAX_COORDS) -> dict[str, Any]:
    """One map within ``max_keys`` keys, as `fit_coordinate` fits coords: a read filter, a span's coords."""
    return _fold(_fit_entries(value, "coords", []), max_keys, FOLD_KEY, "coords", [])


def fit_key(key: Any) -> str:
    """One key as a map stores it: a grouping axis named by a read (`by=`)."""
    return _fit_key(key, "coords", [])


def _fit_entries(value: Any, map_name: str, changes: list) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    if type(value) is dict and _is_kept_map(value):
        return value
    out: dict[str, Any] = {}
    for key, item in value.items():
        if item is None:
            continue
        stored_key = _fit_key(key, map_name, changes)
        out[stored_key] = _fit_value(item, map_name, key, stored_key, changes)
    return out


def _is_kept_map(value: dict) -> bool:
    """Whether every entry of ``value`` is stored as sent: one loop, the common types first (R4)."""
    for key, item in value.items():
        if type(key) is not str or not _is_kept_text(key):
            return False
        kind = type(item)
        if kind is str:
            if not _is_kept_text(item):
                return False
        elif kind is int:
            if not -_INT64 <= item < _INT64:
                return False
        elif kind is float:
            if not math.isfinite(item):
                return False
        elif kind is not bool and not _is_kept_value(item):
            return False
    return True


def _is_kept_key(key: Any) -> bool:
    return type(key) is str and _is_kept_text(key)


def _is_kept_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return True
    if isinstance(value, int):
        return -_INT64 <= value < _INT64
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, str):
        return type(value) is str and _is_kept_text(value)
    return not isinstance(value, _NESTED)


def _to_plain_text(value: Any) -> Any:
    """A `str` subclass (a `StrEnum` member, `numpy.str_`) as the plain text JSON sends for it; anything else as is.
    `str.__str__`, not `str()`: a `(str, Enum)` member's `str()` is its class-qualified name."""
    return str.__str__(value) if isinstance(value, str) and type(value) is not str else value


def _to_text(value: Any) -> str:
    """``str(value)``; an int too long for it (past 4,300 digits) as its hex."""
    try:
        return str(value)
    except ValueError:
        if isinstance(value, int):
            return hex(value)
        raise


def _is_kept_text(text: str) -> bool:
    return len(text) <= MAX_TEXT_CHARS and "\x00" not in text and (text.isascii() or _is_encodable(text))


def _is_encodable(text: str) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _fit_key(key: Any, map_name: str, changes: list) -> str:
    key = _to_plain_text(key)
    if _is_kept_key(key):
        return key
    if not isinstance(key, str):
        text = _to_text(key)
        stored = _make_short_text(text, type(key).__name__, text)
        changes.append(CoordinateChange(map_name, text, FitReason.NOT_TEXT_KEY, stored))
        return stored
    stored = _make_short_text(key, "str", key)
    reason = FitReason.LONG_TEXT if len(key) > MAX_TEXT_CHARS else FitReason.UNSTORABLE_TEXT
    changes.append(CoordinateChange(map_name, key, reason, stored, len(key)))
    return stored


def _fit_value(value: Any, map_name: str, key: Any, stored_key: str, changes: list) -> Any:
    """``value`` as stored. Every changed value carries a fingerprint of its type and original (O2), so it never
    equals a value a caller sent: the list ``[1]`` is not the text ``"[1]"``, NaN is not ``"nan"``."""
    value = _to_plain_text(value)
    if _is_kept_value(value):
        return value
    if isinstance(value, str):
        reason = FitReason.LONG_TEXT if len(value) > MAX_TEXT_CHARS else FitReason.UNSTORABLE_TEXT
        stored, size = _make_short_text(value, "str", value), len(value)
    elif isinstance(value, float):
        reason, size = FitReason.NOT_FINITE, 0
        stored = _make_short_text(repr(value), "float", repr(value))
    elif isinstance(value, int):
        reason, size = FitReason.BIG_INT, 0
        text = _to_text(value)
        stored = _make_short_text(text, "int", text)
    else:
        text = _to_json(value)
        reason, size = FitReason.NESTED, 0
        stored = _make_short_text(text, "json", text)
    changes.append(CoordinateChange(map_name, _to_text(_to_plain_text(key)), reason, stored_key, size))
    return stored


def _make_short_text(readable: str, tag: str, original: str) -> str:
    """``readable``'s start, made storable, then MARK and a fingerprint of ``tag`` and ``original``: MAX_TEXT_CHARS
    at most."""
    digest = hashlib.sha256(f"{tag}:{original}".encode("utf-8", "surrogatepass")).hexdigest()
    return _to_storable_text(readable)[:PREFIX_CHARS] + MARK + digest[:DIGEST_CHARS]


def _to_storable_text(text: str) -> str:
    """NUL as a literal ``\\0`` and a lone surrogate as U+FFFD, as the SDK stores sample text."""
    text = text.replace("\x00", "\\0")
    if text.isascii() or _is_encodable(text):
        return text
    return "".join("�" if "\ud800" <= char <= "\udfff" else char for char in text)


def _to_json(value: Any) -> str:
    """Canonical JSON text (sorted keys, tight separators). What JSON cannot hold as is (a map whose keys mix types,
    an int past 4,300 digits) is written from its plain copy (`_to_plain`); `repr` only past that (a cycle)."""
    try:
        return _dump_json(value)
    except (TypeError, ValueError):
        pass
    try:
        return _dump_json(_to_plain(value))
    except (TypeError, ValueError, RecursionError):
        return _to_repr(value)


def _dump_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_to_json_value)


def _to_json_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, (set, frozenset)):
        return sorted(value, key=_to_json)
    return str(value)


def _to_plain(value: Any) -> Any:
    """``value`` as plain JSON values, independent of insertion order: a map with a key that is not text is its
    ``[key, value]`` pairs in sorted order (so the int ``1`` and the text ``"1"`` stay two keys), and an int too long
    for `str` is its hex."""
    if isinstance(value, Mapping):
        pairs = [(_to_plain(key), _to_plain(item)) for key, item in value.items()]
        if all(type(key) is str for key, _ in pairs):
            return dict(pairs)
        return sorted(([key, item] for key, item in pairs), key=_dump_json)
    if isinstance(value, (list, tuple)):
        return [_to_plain(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_to_plain(item) for item in value), key=_dump_json)
    if isinstance(value, int) and not isinstance(value, bool):
        return value if value.bit_length() < 4096 else _to_text(value)
    return _to_plain_text(value) if isinstance(value, (str, float, bool)) or value is None else _to_text(value)


def _to_repr(value: Any) -> str:
    try:
        return repr(value)
    except ValueError:  # an int past 4,300 digits inside a cycle
        return f"<{type(value).__name__}>"


def _get_canonical(value: Any) -> Any:
    """The value as the server hashes it: an integral float within int64 is that int; a bool stays a bool; a `str`
    subclass is its plain text."""
    if isinstance(value, float) and value.is_integer() and abs(value) < _INT64:
        return int(value)
    return _to_plain_text(value)


def _is_same(left: Any, right: Any) -> bool:
    left, right = _get_canonical(left), _get_canonical(right)
    return type(left) is type(right) and left == right


def _get_free_key(key: str, taken: Mapping) -> str:
    while key in taken:
        key += MOVED_SUFFIX
    return key


def _move_shared_keys(
    coords: dict[str, Any], labels: dict[str, Any], changes: list
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Labels with no key a coord has (D4): a same-value label is dropped, nothing is lost; another value moves to
    `<key>.label`, or, when that key is taken too, is returned to be folded."""
    shared = coords.keys() & labels.keys() if coords and labels else ()
    if not shared:
        return labels, {}
    out, forced = dict(labels), {}
    for key in sorted(shared):
        value = out.pop(key)
        if _is_same(value, coords[key]):
            continue
        target = _fit_key(key + MOVED_SUFFIX, "labels", [])
        if target in coords or target in out:
            forced[key] = value
            continue
        out[target] = value
        changes.append(CoordinateChange("labels", key, FitReason.MOVED, target))
    return out, forced


def _mark_folded_moves(changes: list, forced: dict[str, Any]) -> list:
    """``changes`` naming where a moved label finally is: a label whose `<key>.label` was taken (``forced``), or was
    then folded past the label limit, is `MOVED_FOLDED` under the caller's key, not a fold of a key it never sent."""
    moved = {change.stored_key: change for change in changes if change.reason is FitReason.MOVED}
    folded_moves = {
        change.key: change.stored_key
        for change in changes
        if change.reason is FitReason.FOLDED and change.map_name == "labels" and (change.key in moved or change.key in forced)
    }
    if not folded_moves:
        return changes
    out = []
    for change in changes:
        if change.reason is FitReason.MOVED and change.stored_key in folded_moves:
            out.append(change._replace(reason=FitReason.MOVED_FOLDED, stored_key=folded_moves[change.stored_key]))
        elif change.reason is FitReason.FOLDED and change.map_name == "labels" and change.key in folded_moves:
            if change.key in forced:
                out.append(change._replace(reason=FitReason.MOVED_FOLDED))
        else:
            out.append(change)
    return out


def _fold(
    entries: dict[str, Any],
    max_keys: int,
    fold_key: str,
    map_name: str,
    changes: list,
    forced: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """``entries`` within ``max_keys``: the first ``max_keys - 1`` keys in sorted order stay; the rest, a sent key
    named ``fold_key`` and ``forced`` go into one ``fold_key`` entry. Only when needed, so a fitted map stays."""
    if len(entries) <= max_keys and not forced:
        return entries
    own = sorted(key for key in entries if key != fold_key)
    folded = {key: entries[key] for key in own[max_keys - 1:]}
    if fold_key in entries:
        folded[fold_key] = entries[fold_key]
    folded.update(forced or {})
    out = {key: entries[key] for key in own[: max_keys - 1]}
    out[fold_key] = _make_fold_value(folded)
    changes.extend(CoordinateChange(map_name, key, FitReason.FOLDED, fold_key) for key in sorted(folded))
    return out


def _make_fold_value(folded: dict[str, Any]) -> str:
    """One text for the folded pairs, readable start and fingerprint both from the canonical values, so ``8`` and
    ``8.0`` (one coordinate to the server) fold to one text."""
    canonical = {key: _get_canonical(value) for key, value in folded.items()}
    readable = ", ".join(
        f"{key}={value if isinstance(value, str) else _to_json(value)}" for key, value in sorted(canonical.items())
    )
    return _make_short_text(readable, "more", _to_json(canonical))
