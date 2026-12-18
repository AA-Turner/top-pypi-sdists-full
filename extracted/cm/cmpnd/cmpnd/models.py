"""Span types, the value serializer and truncator spans use, and eval run builders.

A trace's and a span's lifecycle types live in ``cmpnd.trace_lifecycle``.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from cmpnd_ingest.storable import strip_unstorable

from . import imaging

# The server cannot store U+0000 or a lone surrogate (`cmpnd_ingest.storable`), and a
# captured input/output/attribute string, or the text of an exception quoting that
# data, can legitimately contain them, so the SDK strips them before it sends.
#
# "Chokepoint" is load-bearing and is a property of the callers, not just of
# this function: every payload field bound for a JSON *or* text column goes
# through _safe_serialize (or _strip_unstorable / _strip_unstorable_opt for a
# value already known to be a string). Anything that hand-rolls its own
# serializer instead reopens the hole — the optimizer tracker and the
# dataset/deploy payload builders therefore route through here too.
_strip_unstorable = strip_unstorable


def _strip_unstorable_opt(s: str | None) -> str | None:
    """``_strip_unstorable`` for an optional string, preserving ``None``.

    For the top-level payload fields that are plain strings on the wire and land
    in text columns (notably ``error_message``, which is ``str(exception)`` and
    so routinely quotes the very captured data the code point came from) — they
    never pass through ``_safe_serialize``.
    """
    return None if s is None else _strip_unstorable(s)


def _type_name(value: Any) -> str:
    """Scrubbed class name of ``value``, for the type tags and marker strings
    below. CPython refuses an un-storable code point in a real class name, so
    this is defensive: a metaclass answering ``__name__`` itself is the only way
    one arrives, and the scrub costs one call at each interpolation site."""
    return _strip_unstorable(type(value).__name__)


def _is_lm15_value(value: Any) -> bool:
    """Whether ``value`` is an lm15 object, or the typed ``Prompt`` a DSPy adapter renders from them.

    DSPy vendors lm15 as ``dspy._vendor.lm15``. Its ``Prompt`` lives in
    ``dspy.adapters.base`` and holds lm15 messages.
    """
    module = type(value).__module__
    if module == "lm15" or module.startswith(("lm15.", "dspy._vendor.lm15")):
        return True
    return module == "dspy.adapters.base" and type(value).__name__ == "Prompt"


def _compact_dataclass(value: Any, _stack: set[int]) -> dict[str, Any]:
    """An lm15 dataclass as a dict without its null and empty fields.

    lm15 objects carry many optional fields, such as a request's eighteen
    ``config`` settings and an empty ``continuation`` on every message and part,
    that are null or empty on almost every call. lm15's own serializer omits
    them, and so does this. ``0``, ``False`` and ``""`` stay. The adapter's
    ``Prompt`` and the LM call's ``Request`` serialize their messages by the
    same rule, so the span references that compare them still match. Nested
    lm15 objects are compacted too, and ``provider_data`` stays. The LM
    callback later drops the request a Responses reply echoes back
    (``helpers.without_request_echo``).
    """
    import dataclasses

    compact: dict[str, Any] = {}
    for member in dataclasses.fields(value):
        serialized = _safe_serialize(getattr(value, member.name), _stack)
        if serialized is None or serialized == [] or serialized == {}:
            continue
        compact[_strip_unstorable(member.name)] = serialized
    return compact


def _safe_serialize(value: Any, _stack: set[int] | None = None) -> Any:
    """Recursively serialize a value to JSON-safe types.

    Handles DSPy types like Prediction, SignatureMeta, Example, etc.
    Also handles custom classes, dataclasses, and other objects.

    Uses a stack-based approach to detect true circular references (cycles),
    not just objects that appear multiple times in the structure.
    """
    # Track objects currently being serialized (the stack) to detect cycles
    if _stack is None:
        _stack = set()

    if value is None:
        return None

    # Primitives - JSON safe (no need to track these). Strings are scrubbed of
    # jsonb-un-storable code points; numerics/bools can't carry any.
    if isinstance(value, str):
        return _strip_unstorable(value)
    if isinstance(value, (int, float, bool)):
        return value

    # UUID
    if isinstance(value, UUID):
        return str(value)

    # Datetime
    if isinstance(value, datetime):
        return value.isoformat()

    # Bytes
    if isinstance(value, bytes):
        try:
            return _strip_unstorable(value.decode("utf-8"))
        except Exception:
            return f"<bytes: {len(value)} bytes>"

    # Enums — recurse so a string-backed member value is scrubbed (real enums
    # like SpanType have clean values, so this is a no-op for them; it only
    # strips a pathological NUL/lone-surrogate value).
    if isinstance(value, Enum):
        return _safe_serialize(value.value, _stack)

    # Types/classes (like SignatureMeta). repr() of a class is whatever its
    # metaclass says — DSPy's interpolates the signature's instructions and field
    # metadata — so it is captured text, not a bounded label.
    if isinstance(value, type):
        return _strip_unstorable(repr(value))

    # For compound types, check for cycles using object identity
    obj_id = id(value)
    if obj_id in _stack:
        # True cycle detected - we're currently serializing this object
        return f"<circular ref: {_type_name(value)}>"

    # Add to stack before recursing into compound types
    _stack.add(obj_id)

    try:
        # Sets and frozensets
        if isinstance(value, (set, frozenset)):
            return [_safe_serialize(v, _stack) for v in value]

        # Lists and tuples
        if isinstance(value, (list, tuple)):
            return [_safe_serialize(v, _stack) for v in value]

        # Dicts (keys become jsonb object keys, so scrub them too)
        if isinstance(value, dict):
            return {_strip_unstorable(str(k)): _safe_serialize(v, _stack) for k, v in value.items()}

        # DSPy Prediction and similar - has toDict method
        if hasattr(value, "toDict") and callable(value.toDict):
            try:
                return _safe_serialize(value.toDict(), _stack)
            except Exception:
                pass  # Fall through to other methods

        # Dataclasses
        try:
            import dataclasses

            if dataclasses.is_dataclass(value) and not isinstance(value, type):
                if _is_lm15_value(value):
                    return _compact_dataclass(value, _stack)
                return _safe_serialize(dataclasses.asdict(value), _stack)
        except Exception:
            pass

        # Pydantic models
        if hasattr(value, "model_dump") and callable(value.model_dump):  # pyright: ignore[reportAttributeAccessIssue]
            try:
                return _safe_serialize(value.model_dump(), _stack)  # pyright: ignore[reportAttributeAccessIssue]
            except Exception:
                pass

        # Pydantic v1 models
        if hasattr(value, "dict") and callable(value.dict) and hasattr(value, "__fields__"):  # pyright: ignore[reportAttributeAccessIssue]
            try:
                return _safe_serialize(value.dict(), _stack)  # pyright: ignore[reportAttributeAccessIssue]
            except Exception:
                pass

        # Objects with __dict__ (general objects, custom classes). Attribute
        # names become jsonb object keys, so scrub them like dict keys.
        if hasattr(value, "__dict__"):
            try:
                obj_dict = {
                    _strip_unstorable(k): _safe_serialize(v, _stack)
                    for k, v in value.__dict__.items()
                    if not k.startswith("_")
                }
                # Add type info for clarity
                obj_dict["__type__"] = _type_name(value)
                return obj_dict
            except Exception:
                pass

        # Objects with __slots__ but no __dict__
        if hasattr(value, "__slots__"):
            try:
                obj_dict = {}
                for slot in value.__slots__:  # pyright: ignore[reportAttributeAccessIssue]
                    if not slot.startswith("_") and hasattr(value, slot):
                        obj_dict[_strip_unstorable(slot)] = _safe_serialize(getattr(value, slot), _stack)
                obj_dict["__type__"] = _type_name(value)
                return obj_dict
            except Exception:
                pass

        # Final fallback - convert to string
        try:
            return _strip_unstorable(str(value))
        except Exception:
            return f"<unserializable: {_type_name(value)}>"

    finally:
        # Remove from stack after we're done serializing this object
        _stack.discard(obj_id)


from . import configuration  # noqa: E402

_MAX_FIELD_JSON_SIZE = 65536  # 64 KB — a whole-payload cap, not just per-leaf
_MAX_DICT_KEYS = 50  # nested-dict key ceiling; root exempt from the ceiling
_MAX_LIST_PREVIEW_ITEMS = 10  # a truncated list previews at most its first ten items

# The keys truncate_field writes into a truncation envelope. A dict with
# _truncated true, a _type, a _preview and no other keys is an envelope an
# earlier pass made. The trace view reads envelopes by the same rule
# (serve/internal/web/views/format.go, jsonTruncation).
_ENVELOPE_KEYS = frozenset(
    {
        "_truncated",
        "_type",
        "_size_bytes",
        "_size_chars",
        "_total_items",
        "_shown_items",
        "_total_keys",
        "_shown_keys",
        "_preview",
    }
)


def truncate_field(value: Any, max_size: int = _MAX_FIELD_JSON_SIZE, depth: int = 0) -> Any:
    """Structurally truncate a value whose JSON exceeds ``max_size``.

    Preserves shape instead of collapsing to a flat string preview: a dict stays
    a dict, a list stays a list with its tail summarized, and only the oversized
    leaves become ``{"_truncated": True, ...}`` envelopes. Lives here (not in
    ``helpers``) because ``helpers`` imports ``models``; ``helpers.truncate_field``
    delegates to this so both the callback capture path and ``OpenSpan.close``
    share one truncator. ``max_size`` is a whole-payload bound: the
    returned value serializes within ``max_size`` at the top level (depth 0), not
    merely per leaf. ``depth`` exempts the root ``inputs``/``outputs`` dict from the
    nested-dict key ceiling (it still obeys the whole-payload bound — see
    ``_truncate_dict``)."""
    if value is None:
        return None

    if isinstance(value, str):
        # Gate on serialized JSON length — the same measure the list/dict/scalar
        # branches and the exporter use. json.dumps quotes and (ensure_ascii
        # default) escapes non-ASCII to \uXXXX, matching the exporter's wire
        # bytes (exporter.py); a raw char count or UTF-8 byte count both
        # undercount that. _size_chars stays the char count.
        if len(json.dumps(value)) > max_size:
            # An oversized inline image would otherwise lose every pixel to the
            # 1000-char fragment below. If the value is a raster image data URI
            # and Pillow is available, keep a small COMPLETE thumbnail in the
            # _preview slot and flip _type to "image" so the reader can render it.
            # Returns None (→ plain-string truncation) for non-images, no Pillow,
            # or any failure, so this path is purely additive and never raises.
            thumbnail = imaging.image_thumbnail(value, max_size)
            if thumbnail is not None:
                return {
                    "_truncated": True,
                    "_type": "image",
                    "_size_chars": len(value),
                    "_preview": thumbnail,
                }
            return {
                "_truncated": True,
                "_type": "string",
                "_size_chars": len(value),
                "_preview": value[: min(1000, max_size)],
            }
        return value

    if isinstance(value, list):
        try:
            serialized = json.dumps(value, default=str)
        except (TypeError, ValueError):
            return value
        if len(serialized) <= max_size:
            return value
        shown = _truncate_list_items(value[:_MAX_LIST_PREVIEW_ITEMS], max_size, len(value), len(serialized), depth)
        # Whole-payload guard: drop trailing preview items until the emitted
        # envelope fits max_size (keep >=1 so the list's shape is never lost).
        while len(shown) > 1 and not _fits(_list_result(value, shown, len(serialized)), max_size):
            shown.pop()
        return _list_result(value, shown, len(serialized))

    if isinstance(value, dict):
        # Fast path: the whole dict fits — keep every key and value intact.
        try:
            serialized = json.dumps(value, default=str)
            if len(serialized) <= max_size:
                return value
        except (TypeError, ValueError):
            pass  # unserializable whole → fall through to per-key handling
        if _is_envelope(value):
            return _shrink_envelope(value, max_size, depth)
        return _truncate_dict(value, max_size, depth)

    # Scalars / other: stringify and cap.
    try:
        serialized = json.dumps(value, default=str)
        if len(serialized) > max_size:
            return {
                "_truncated": True,
                "_type": type(value).__name__,
                "_size_bytes": len(serialized),
                "_preview": serialized[: min(1000, max_size)],
            }
    except (TypeError, ValueError):
        str_value = str(value)
        if len(str_value) > max_size:
            return {
                "_truncated": True,
                "_type": type(value).__name__,
                "_size_chars": len(str_value),
                "_preview": str_value[: min(1000, max_size)],
            }
    return value


def _is_envelope(value: dict[Any, Any]) -> bool:
    """Whether ``value`` is a truncation envelope an earlier pass made."""
    return (
        value.get("_truncated") is True
        and isinstance(value.get("_type"), str)
        and "_preview" in value
        and value.keys() <= _ENVELOPE_KEYS
    )


def _shrink_envelope(envelope: dict[Any, Any], max_size: int, depth: int) -> dict[Any, Any]:
    """An envelope from an earlier pass, shrunk to ``max_size`` as one envelope.

    The SDK truncates a field at capture and again in ``OpenSpan.close``.
    Wrapping the first envelope in a second one would report the size of the
    first pass's output instead of the user's value, and the trace view would
    draw two bands. So this keeps the envelope's record of the original value
    (``_type``, ``_size_bytes`` / ``_size_chars``, ``_total_items`` /
    ``_total_keys``) and shrinks only ``_preview``."""
    typ = envelope["_type"]
    preview = envelope["_preview"]

    if typ == "list" and isinstance(preview, list):
        total_items = envelope.get("_total_items", len(preview))
        shown = _truncate_list_items(preview, max_size, total_items, envelope.get("_size_bytes", 0), depth)
        while len(shown) > 1 and not _fits({**envelope, "_shown_items": len(shown), "_preview": shown}, max_size):
            shown.pop()
        return {**envelope, "_shown_items": len(shown), "_preview": shown}

    if typ == "dict" and isinstance(preview, dict):
        overhead = len(json.dumps({**envelope, "_preview": {}}, default=str))
        kept = _truncate_dict(preview, max(0, max_size - overhead), depth)
        if _is_envelope(kept):
            kept = kept["_preview"]  # it dropped keys; the outer envelope records the total
        return {**envelope, "_shown_keys": len(kept), "_preview": kept}

    if typ == "image" and isinstance(preview, str):
        thumbnail = imaging.image_thumbnail(preview, max_size)
        if thumbnail is not None:
            return {**envelope, "_preview": thumbnail}
        # A cut thumbnail is a data URI fragment, which must not be read as an image.
        return _cut_preview({**envelope, "_type": "string"}, preview, max_size)

    if isinstance(preview, str):
        return _cut_preview(envelope, preview, max_size)

    return envelope


def _cut_preview(envelope: dict[Any, Any], preview: str, max_size: int) -> dict[Any, Any]:
    """``envelope`` with the longest prefix of its string ``_preview`` that serializes within ``max_size``.

    A binary search over the prefix length, because a character can take up to
    six bytes in JSON (``\\u00e9``), so the byte excess does not say how many
    characters to drop."""
    low, high = 0, len(preview)
    while low < high:
        mid = (low + high + 1) // 2
        if _fits({**envelope, "_preview": preview[:mid]}, max_size):
            low = mid
        else:
            high = mid - 1
    return {**envelope, "_preview": preview[:low]}


def _fits(obj: Any, max_size: int) -> bool:
    """Whether ``obj`` serializes within ``max_size`` — the whole-payload measure
    (``json.dumps``, ``default=str``, ``ensure_ascii`` default) the exporter ships."""
    return len(json.dumps(obj, default=str)) <= max_size


def _truncate_list_items(items: list[Any], max_size: int, total_items: int, size_bytes: int, depth: int) -> list[Any]:
    """The preview items of an over-budget list, allocated by value.

    The same rule as ``_truncate_dict``: an item no larger than an even share of
    the budget is kept whole, and the large items split what the small ones leave.
    A fixed per-item share would cut a two-message prompt to a fifth of what it
    could keep. The envelope's own keys and the separators are reserved first, so
    the whole-payload guard rarely has to drop an item. An oversized first item
    still survives as its own nested envelope, so ``_preview`` is never empty.
    """
    sizes: list[int] = []
    for item in items:
        try:
            sizes.append(len(json.dumps(item, default=str)))
        except (TypeError, ValueError):
            sizes.append(max_size + 1)  # treat unserializable as large
    overhead = len(json.dumps(_list_result([None] * total_items, [], size_bytes))) + 2 * len(items)
    budget = max(0, max_size - overhead)
    small_floor = budget // max(1, len(items))
    small = [size <= small_floor for size in sizes]
    used = sum(size for size, is_small in zip(sizes, small) if is_small)
    n_large = small.count(False)
    per_large = max(256, (budget - used) // n_large) if n_large else 0
    return [item if is_small else truncate_field(item, per_large, depth + 1) for item, is_small in zip(items, small)]


def _list_result(value: list[Any], shown: list[Any], size_bytes: int) -> dict[Any, Any]:
    """A list-truncation envelope over ``shown`` (the surviving preview items)."""
    return {
        "_truncated": True,
        "_type": "list",
        "_total_items": len(value),
        "_shown_items": len(shown),
        "_size_bytes": size_bytes,
        "_preview": shown,
    }


def _dict_result(preview: dict[Any, Any], total_keys: int, capped: bool) -> dict[Any, Any]:
    """Either the inline kept-keys map (nothing dropped) or, when keys were
    dropped, the ``_type:"dict"`` envelope with the kept keys under ``_preview``
    (never inline beside the markers, so a user key can't be clobbered)."""
    if not capped:
        return preview
    return {
        "_truncated": True,
        "_type": "dict",
        "_total_keys": total_keys,
        "_shown_keys": len(preview),
        "_preview": preview,
    }


def _truncate_dict(value: dict[Any, Any], max_size: int, depth: int) -> dict[Any, Any]:
    """Truncate an over-budget dict with value-aware allocation, a nested-dict key
    ceiling, and a whole-payload size guard.

    Never drops a key to save a sibling's bytes (a missing key reads as "data
    wasn't captured" whereas a truncated value reads as
    expected): keeps small values whole and splits the remaining budget across
    the large ones. Two things can still drop keys, both recorded via a
    ``_type:"dict"`` envelope (``_total_keys``/``_shown_keys``, kept keys nested
    under ``_preview`` so a user key named like a marker can't be clobbered):

    - the **key ceiling**: nested dicts (``depth > 0``) beyond ``_MAX_DICT_KEYS``
      keep the first ``_MAX_DICT_KEYS`` keys; the root (``depth == 0``) is exempt.
    - the **whole-payload guard**: ``max_size`` bounds the emitted payload as a
      whole (not just each leaf), so after assembly any dict — root included —
      sheds trailing keys until it serializes within ``max_size``. The root thus
      keeps all fields when they fit and is trimmed with a marker when they
      don't."""
    items = list(value.items())
    over_ceiling = depth > 0 and len(items) > _MAX_DICT_KEYS
    kept = items[:_MAX_DICT_KEYS] if over_ceiling else items

    # Shallow sizing: one dumps per kept value (not a recursive re-serialize).
    sizes: dict[Any, int] = {}
    for k, v in kept:
        try:
            sizes[k] = len(json.dumps(v, default=str))
        except (TypeError, ValueError):
            sizes[k] = max_size + 1  # treat unserializable as large
    small_floor = max_size // max(1, len(kept))
    small_keys = {k for k, _ in kept if sizes[k] <= small_floor}
    large = [(k, v) for k, v in kept if k not in small_keys]
    used = sum(sizes[k] for k in small_keys)
    remaining = max(0, max_size - used)
    per_large = max(256, remaining // len(large)) if large else 0

    preview: dict[Any, Any] = {}
    for k, v in kept:
        preview[k] = v if k in small_keys else truncate_field(v, per_large, depth + 1)

    # Whole-payload guard: shed trailing keys until the emitted value fits. Once
    # any key is dropped (here or by the ceiling) the result must carry markers,
    # so the fit check measures the envelope form from that point on.
    total_keys = len(items)
    capped = over_ceiling
    while preview and not _fits(_dict_result(preview, total_keys, capped), max_size):
        preview.popitem()  # drop the last (trailing) key
        capped = True
    return _dict_result(preview, total_keys, capped)


def _cut_string(value: str, max_size: int) -> str:
    """``value`` cut to serialize within ``max_size``, with a marker naming its length.

    For values that must stay strings on the wire, where a truncation envelope
    would change the type a reader expects.
    """
    if len(json.dumps(value)) <= max_size:
        return value
    marker = f"\n\n… (truncated, {len(value)} chars total)"
    keep = max(0, max_size - len(json.dumps(marker)))
    while keep > 0:
        over = len(json.dumps(value[:keep] + marker)) - max_size
        if over <= 0:
            break
        keep -= over
    return value[: max(0, keep)] + marker


def _truncate_repl_history(entries: list[Any], max_size: int) -> list[Any]:
    """An RLM ``repl_history`` bounded by ``max_size`` that is still a list of turns.

    Every turn keeps its keys and its small values. The long string values
    (reasoning, code, interpreter output) share what the small ones leave, the
    same by-value rule the dict and list branches of ``truncate_field`` use, and
    each is cut with a marker so the notebook still reads a string. Only when the
    turns' keys alone overflow the budget are the oldest turns dropped; each turn
    carries its own ``turn`` number, so the ones kept are still labelled.
    """
    if _fits(entries, max_size):
        return entries
    leaves = [
        (i, k, v)
        for i, entry in enumerate(entries)
        if isinstance(entry, dict)
        for k, v in entry.items()
        if isinstance(v, str)
    ]
    if not leaves:
        return entries
    hollow = [
        {k: ("" if isinstance(v, str) else v) for k, v in entry.items()} if isinstance(entry, dict) else entry
        for entry in entries
    ]
    budget = max(0, max_size - len(json.dumps(hollow, default=str)))
    sizes = [len(json.dumps(v)) for _, _, v in leaves]
    small_floor = budget // len(leaves)
    used = sum(size for size in sizes if size <= small_floor)
    n_large = sum(1 for size in sizes if size > small_floor)
    per_large = max(64, (budget - used) // n_large) if n_large else 0

    out = [dict(entry) if isinstance(entry, dict) else entry for entry in entries]
    for (i, k, v), size in zip(leaves, sizes):
        if size > small_floor:
            out[i][k] = _cut_string(v, per_large)
    while len(out) > 1 and not _fits(out, max_size):
        out.pop(0)
    return out


def _repl_history_text(entries: list[Any], max_size: int) -> str:
    """``repl_history`` as JSON text whose own JSON encoding fits ``max_size``.

    The text rides inside the attributes object, where its quotes are escaped,
    so it is measured as a JSON string rather than by its length.
    """
    budget = max_size
    text = json.dumps(_truncate_repl_history(entries, budget))
    for _ in range(8):
        size = len(json.dumps(text))
        if size <= max_size or budget <= 1:
            break
        budget = max(1, budget * max_size // size - 1)
        text = json.dumps(_truncate_repl_history(entries, budget))
    return text


def bound_attributes(attributes: dict[str, str], repl_history: list[Any], max_size: int) -> dict[str, str]:
    """The span's attributes, each a string, serializing within ``max_size`` as a whole.

    Every value is first cut to ``max_size`` on its own. When the object still
    overruns, the values are allocated by value, the rule ``truncate_field``
    uses for a dict: a value within an even share of the budget stays whole and
    the large values split what the small ones leave. No key is dropped and no
    value becomes an object, because serve decodes attributes as a map of
    strings. When the keys and the cut markers alone overrun the budget, the
    object is left as small as it can be made.
    """
    attrs = {k: _cut_string(v, max_size) for k, v in attributes.items()}
    if repl_history:
        attrs["repl_history"] = _repl_history_text(repl_history, max_size)
    if _fits(attrs, max_size):
        return attrs

    def cut(key: str, cap: int) -> str:
        # From the original value, so the marker names its real length.
        if key == "repl_history" and repl_history:
            return _repl_history_text(repl_history, cap)
        return _cut_string(attributes[key], cap)

    budget = max(0, max_size - len(json.dumps({k: "" for k in attrs})) + 2 * len(attrs))
    sizes = {k: len(json.dumps(v)) for k, v in attrs.items()}
    small_floor = budget // len(attrs)
    large = [k for k, size in sizes.items() if size > small_floor]
    used = sum(size for k, size in sizes.items() if k not in large)
    per_large = max(2, (budget - used) // len(large)) if large else 0
    for key in large:
        attrs[key] = cut(key, per_large)

    # The allocation is exact only up to rounding and marker text, so shave the
    # largest value until the object fits or no value can shrink further.
    while not _fits(attrs, max_size):
        key = max(attrs, key=lambda k: len(json.dumps(attrs[k])))
        size = len(json.dumps(attrs[key]))
        over = len(json.dumps(attrs)) - max_size
        shrunk = cut(key, max(2, size - over))
        if len(json.dumps(shrunk)) >= size:
            break
        attrs[key] = shrunk
    return attrs


class SpanType(str, Enum):
    """DSPy-specific span types matching backend schema."""

    UNKNOWN = "unknown"
    MODULE = "module"
    PREDICT = "predict"
    CHAIN_OF_THOUGHT = "chain_of_thought"
    REACT = "react"
    RLM = "rlm"
    RETRIEVE = "retrieve"
    LM_CALL = "lm_call"
    ADAPTER_FORMAT = "adapter_format"
    ADAPTER_PARSE = "adapter_parse"
    TOOL = "tool"
    INTERPRETER_EXECUTE = "interpreter_execute"
    SIGNATURE_VALIDATE = "signature_validate"
    DEMO_SELECT = "demo_select"
    OPTIMIZATION = "optimization"
    EVALUATION = "evaluation"


class TraceStatus(str, Enum):
    """Trace execution status."""

    UNSET = "unset"
    OK = "ok"
    ERROR = "error"


@dataclass
class LMUsageObservationV1:
    """Provider-usage evidence attached to one SDK-observed LM call.

    Optional counters preserve the distinction between an absent measurement
    and a reported zero. ``provider_cost`` accepts only a provider-origin amount.
    DSPy and LiteLLM calculated costs do not belong here.
    """

    source_observation_id: str = field(default_factory=lambda: str(uuid4()))
    observed_at: datetime | None = None
    usage_reported: bool = False
    usage_raw: dict[str, Any] | None = None
    usage_dialect: str | None = None
    normalization_version: int = 1
    prompt_inclusion: str | None = None
    model_requested: str | None = None
    model_reported: str | None = None
    service_tier_requested: str | None = None
    service_tier_effective: str | None = None
    cache_ttl_requested: str | None = None
    provider_cost: str | None = None
    provider_cost_currency: str | None = None
    dspy_client_cache_hit: bool | None = None
    binding: str | None = None
    sdk_call_id: str | None = None
    provider_response_id: str | None = None
    egress_call_id: str | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    fresh_input_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    cache_write_5m_tokens: int | None = None
    cache_write_1h_tokens: int | None = None
    reasoning_tokens: int | None = None
    audio_prompt_tokens: int | None = None
    audio_completion_tokens: int | None = None
    outcome: str | None = None

    def to_api_dict(self) -> dict[str, Any]:
        """Return the versioned wire object with a deterministic digest."""
        payload = {
            "schema_version": 1,
            "source_observation_id": self.source_observation_id,
            "observed_at": self.observed_at.isoformat() if self.observed_at else None,
            "usage_reported": self.usage_reported,
            "usage_raw": _safe_serialize(self.usage_raw),
            "usage_dialect": self.usage_dialect,
            "normalization_version": self.normalization_version,
            "prompt_inclusion": self.prompt_inclusion,
            "model_requested": self.model_requested,
            "model_reported": self.model_reported,
            "service_tier_requested": self.service_tier_requested,
            "service_tier_effective": self.service_tier_effective,
            "cache_ttl_requested": self.cache_ttl_requested,
            "provider_cost": self.provider_cost,
            "provider_cost_currency": self.provider_cost_currency,
            "dspy_client_cache_hit": self.dspy_client_cache_hit,
            "binding": self.binding,
            "sdk_call_id": self.sdk_call_id,
            "provider_response_id": self.provider_response_id,
            "egress_call_id": self.egress_call_id,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "fresh_input_tokens": self.fresh_input_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_write_tokens": self.cache_write_tokens,
            "cache_write_5m_tokens": self.cache_write_5m_tokens,
            "cache_write_1h_tokens": self.cache_write_1h_tokens,
            "reasoning_tokens": self.reasoning_tokens,
            "audio_prompt_tokens": self.audio_prompt_tokens,
            "audio_completion_tokens": self.audio_completion_tokens,
            "outcome": self.outcome,
        }
        safe_payload = _safe_serialize(payload)
        if not isinstance(safe_payload, dict):
            raise TypeError("LM usage observation did not serialize to a JSON object")
        canonical = json.dumps(safe_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        safe_payload["source_payload_digest"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return safe_payload


class EvalRunStatus(str, Enum):
    """Evaluation run status."""

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EvalExampleStatus(str, Enum):
    """Evaluation example status."""

    PENDING = "pending"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class EvalExampleBuilder:
    """Builder for individual evaluation example results."""

    # eval_run_id links the example to its run (`ev_…`/UUID, server-assigned,
    # so str | None — it mirrors the run's id, which is None until eval start).
    # example_id is NOT carried: the server mints it on ingest, so
    # the SDK never sends one. trace_id stays a UUID (OTel, Family 1).
    eval_run_id: str | None
    example_index: int

    trace_id: UUID | None = None
    example_hash: str | None = None

    # Input/Output
    inputs: dict[str, Any] = field(default_factory=dict)
    expected_output: dict[str, Any] = field(default_factory=dict)
    actual_output: dict[str, Any] = field(default_factory=dict)

    # Scoring
    score: float = 0.0
    passed: bool = False

    # Metrics
    duration_ns: int = 0
    total_tokens: int = 0
    cost: float = 0.0

    # Status
    status: EvalExampleStatus = EvalExampleStatus.PENDING
    error_message: str | None = None
    # The class name of the exception that failed the example, such as the
    # metric's ``ValueError``. None when the example did not fail, or when DSPy
    # kept no exception to name.
    error_type: str | None = None

    def set_result(
        self,
        score: float,
        passed: bool,
        actual_output: dict[str, Any],
        duration_ns: int = 0,
        total_tokens: int = 0,
        cost: float = 0.0,
    ) -> None:
        """Set the evaluation result for this example."""
        self.score = score
        self.passed = passed
        self.actual_output = actual_output
        self.duration_ns = duration_ns
        self.total_tokens = total_tokens
        self.cost = cost
        self.status = EvalExampleStatus.COMPLETED

    def set_error(self, exception: BaseException) -> None:
        """Mark this example as errored."""
        self.status = EvalExampleStatus.ERROR
        self.error_message = str(exception)
        self.error_type = exception.__class__.__name__

    def to_api_dict(self) -> dict[str, Any]:
        """Convert to API-compatible dictionary."""
        return {
            "eval_run_id": str(self.eval_run_id) if self.eval_run_id else None,
            "trace_id": str(self.trace_id) if self.trace_id else None,
            "example_index": self.example_index,
            "example_hash": self.example_hash,
            "inputs": _safe_serialize(self.inputs),
            "expected_output": _safe_serialize(self.expected_output),
            "actual_output": _safe_serialize(self.actual_output),
            "score": self.score,
            "passed": self.passed,
            "duration_ns": self.duration_ns,
            "total_tokens": self.total_tokens,
            "cost": self.cost,
            "status": self.status.value,
            "error_message": _strip_unstorable_opt(self.error_message),
            "error_type": self.error_type,
        }


@dataclass
class EvalRunBuilder:
    """Mutable builder for tracking evaluation runs."""

    # Server-assigned at eval start (was SDK-minted). Stays None until
    # export_eval_start adopts the server's value (`ev_…` on serve, UUID on
    # observe); the SDK never mints or inspects its shape.
    eval_run_id: str | None = None
    start_time: datetime | None = None

    # Eval Identity (defines comparability)
    # The program the run evaluates: the id serve gave the program name the call
    # declared, else the client's program id, else the id serve gave the name the SDK
    # generated for the evaluated module. None when the run has no program.
    program_id: str | None = None
    # The evaluated module's class, such as "ReAct".
    module_class: str | None = None
    metric_name: str | None = None
    dataset_hash: str | None = None
    dataset_size: int = 0
    signature_summary: str | None = None  # Human-readable: "input1, input2 -> output1"

    # Model Configuration
    model_name: str | None = None
    model_provider: str | None = None

    # Adapter type used (propagated from traces)
    adapter_type: str | None = None

    # Optimization link (set when eval is conducted during an optimization run).
    # Prefixed text id (`op_…`), minted via cmpnd.identity.
    optimization_run_id: str | None = None

    # Status
    status: EvalRunStatus = EvalRunStatus.RUNNING
    error_message: str | None = None
    end_time: datetime | None = None
    duration_ms: int = 0

    # Aggregate Results
    score: float = 0.0
    total_examples: int = 0
    passed_examples: int = 0
    failed_examples: int = 0
    error_examples: int = 0

    # Timing Metrics (computed at finalize)
    avg_duration_ns: int = 0
    p50_duration_ns: int = 0
    p95_duration_ns: int = 0

    # Token/Cost Aggregates
    total_tokens: int = 0
    total_cost: float = 0.0
    avg_tokens_per_example: float = 0.0
    avg_cost_per_example: float = 0.0

    # Metadata
    tags: dict[str, str] = field(default_factory=dict)
    metadata: dict[str, str] = field(default_factory=dict)

    # Snapshot project_tags at construction time to avoid reconfigure races in async export
    project_tags: list[str] | None = field(default_factory=configuration._current_project_tags)

    # Example results (built up during evaluation)
    _examples: list[EvalExampleBuilder] = field(default_factory=list)
    _example_durations: list[int] = field(default_factory=list)

    # Dataset sync fields (populated by callback for payload building)
    _devset: list[Any] = field(default_factory=list)
    _dataset_exists: bool | None = None  # None = not checked yet

    def add_example_result(self, example: EvalExampleBuilder) -> None:
        """Add an example result to the eval run."""
        self._examples.append(example)
        self._example_durations.append(example.duration_ns)
        self.total_tokens += example.total_tokens
        self.total_cost += example.cost

        if example.status == EvalExampleStatus.ERROR:
            self.error_examples += 1
        elif example.passed:
            self.passed_examples += 1
        else:
            self.failed_examples += 1

    def finalize(
        self,
        overall_score: float,
        status: EvalRunStatus = EvalRunStatus.COMPLETED,
        error_message: str | None = None,
    ) -> None:
        """Finalize the eval run with aggregate metrics."""
        self.end_time = datetime.now(timezone.utc)
        if self.start_time:
            self.duration_ms = int((self.end_time - self.start_time).total_seconds() * 1000)

        self.score = overall_score
        self.status = status
        self.error_message = error_message
        self.total_examples = len(self._examples)

        # Compute timing percentiles
        if self._example_durations:
            sorted_durations = sorted(self._example_durations)
            n = len(sorted_durations)
            self.avg_duration_ns = sum(sorted_durations) // n
            self.p50_duration_ns = sorted_durations[n // 2]
            self.p95_duration_ns = sorted_durations[int(n * 0.95)]

        # Compute averages
        if self.total_examples > 0:
            self.avg_tokens_per_example = self.total_tokens / self.total_examples
            self.avg_cost_per_example = self.total_cost / self.total_examples

    def set_error(self, exception: Exception) -> None:
        """Mark the eval run as failed."""
        self.status = EvalRunStatus.FAILED
        self.error_message = str(exception)
        self.end_time = datetime.now(timezone.utc)
        if self.start_time:
            self.duration_ms = int((self.end_time - self.start_time).total_seconds() * 1000)

    def to_start_dict(self) -> dict[str, Any]:
        """Minimal 'running' header for the synchronous eval-start POST.

        Sends the "new" sentinel — the server mints the eval_run_id and returns
        it. Carries only what's needed to persist a running header; per-example
        results and aggregates ship later on the completion PATCH (to_api_dict).
        """
        return {
            "eval_run_id": "new",
            "status": EvalRunStatus.RUNNING.value,
            "program_id": self.program_id,
            "module_class": self.module_class or "",
            # Also under the key a serve from before module_class reads.
            "program_name": self.module_class or "",
            "metric_name": self.metric_name or "",
            "dataset_hash": self.dataset_hash or "",
            "dataset_size": self.dataset_size,
            "signature_summary": self.signature_summary,
            "model_name": self.model_name,
            "model_provider": self.model_provider,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "optimization_run_id": (str(self.optimization_run_id) if self.optimization_run_id else None),
            "project": self.project_tags[0] if self.project_tags else None,
            "project_tags": self.project_tags if self.project_tags else [],
        }

    def to_api_dict(self) -> dict[str, Any]:
        """Convert to API-compatible dictionary."""
        d = {
            "eval_run_id": str(self.eval_run_id) if self.eval_run_id else None,
            "program_id": self.program_id,
            "module_class": self.module_class or "",
            # Also under the key a serve from before module_class reads.
            "program_name": self.module_class or "",
            "metric_name": self.metric_name or "",
            "dataset_hash": self.dataset_hash or "",
            "dataset_size": self.dataset_size,
            "signature_summary": self.signature_summary,
            "model_name": self.model_name,
            "model_provider": self.model_provider,
            "adapter_type": self.adapter_type,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_ms": self.duration_ms,
            "status": self.status.value,
            "error_message": _strip_unstorable_opt(self.error_message),
            "score": self.score,
            "total_examples": self.total_examples,
            "passed_examples": self.passed_examples,
            "failed_examples": self.failed_examples,
            "error_examples": self.error_examples,
            "avg_duration_ns": self.avg_duration_ns,
            "p50_duration_ns": self.p50_duration_ns,
            "p95_duration_ns": self.p95_duration_ns,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "avg_tokens_per_example": self.avg_tokens_per_example,
            "avg_cost_per_example": self.avg_cost_per_example,
            "tags": _safe_serialize(self.tags),
            "metadata": _safe_serialize(self.metadata),
            "examples": [ex.to_api_dict() for ex in self._examples],
            "optimization_run_id": (str(self.optimization_run_id) if self.optimization_run_id else None),
            "project": self.project_tags[0] if self.project_tags else None,
            "project_tags": self.project_tags if self.project_tags else [],
        }

        # Only include dataset block for standalone evals (not part of optimization)
        if self.optimization_run_id is None and self._devset and self.dataset_hash:
            from . import dataset_sync

            include_examples = not self._dataset_exists
            d["dataset"] = dataset_sync.build_dataset_payload(
                devset=self._devset,
                dataset_hash=self.dataset_hash,
                include_examples=include_examples,
            )

        return d
