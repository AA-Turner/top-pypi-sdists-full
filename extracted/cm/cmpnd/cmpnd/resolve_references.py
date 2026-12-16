"""Resolve the span-body references a trace stores.

The SDK stores a value an earlier span of the same trace recorded as a
reference instead of a second copy (:mod:`cmpnd.references` writes them):

- ``{"_same_as": {"span_id", "field", "path"}}`` is the value at ``path`` in
  another span's ``inputs``, ``outputs`` or ``attributes``.
- ``{"_extends": {...}, "_prefix_chars": N, "_suffix": "..."}`` is the first
  ``N`` code points of the named string followed by the suffix.
- A list extension keeps the first ``_prefix_items`` elements and appends ``_items``.

Serve returns span bodies as stored, so a client that wants the value a span
saw resolves them here. A reference whose base is missing, redacted or
truncated, or that leads back to itself, resolves to a band: a ``_truncated``
envelope of ``_type`` ``"reference"`` that names the span (``_ref_span_id``).
``docs/schemas/span-references/vectors.json`` in the source repository pins
the envelopes, the resolved values and the bands.

Resolving one value costs about its own size. An ``_extends`` chain is walked
back to its plain base once, without recursion, and the value is built forward
taking of each earlier turn only the prefix the next turn keeps, so the answer
is copied once. Resolving every span of a chain still produces output that
grows with the square of its turns, which is why callers resolve on request.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any

# The keys a truncation envelope may carry; a band is one of them.
TRUNCATION_MARKERS = frozenset(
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
        "_ref_span_id",
    }
)

FIELDS = ("inputs", "outputs", "attributes")

# The resolved values a Resolver keeps, in characters of their strings. Past
# it the least recently used value is dropped, so resolving a chain in order
# costs one prefix copy per turn and memory stays bounded.
DEFAULT_MEMO_CHARS = 64 << 20


def canonical(span_id: str) -> str:
    """A span id in the form references compare by: hex, no dashes, lower case."""
    return span_id.replace("-", "").lower()


def as_ref(value: Any) -> dict[str, Any] | None:
    """The reference ``value`` is, when it is one: a span id, a field and a path."""
    if (
        isinstance(value, dict)
        and set(value) == {"span_id", "field", "path"}
        and isinstance(value["span_id"], str)
        and value["field"] in FIELDS
        and isinstance(value["path"], list)
    ):
        return value
    return None


def is_same_as(value: Any) -> bool:
    return isinstance(value, dict) and set(value) == {"_same_as"} and as_ref(value["_same_as"]) is not None


def is_extends(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"_extends", "_prefix_chars", "_suffix"}
        and as_ref(value["_extends"]) is not None
        and isinstance(value["_prefix_chars"], int)
    )


def is_list_extension(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == {"_extends", "_prefix_items", "_items"}
        and as_ref(value["_extends"]) is not None
        and type(value["_prefix_items"]) is int
        and value["_prefix_items"] >= 0
        and (
            isinstance(value["_items"], list)
            or (
                is_truncation(value["_items"])
                and value["_items"]["_type"] == "list"
                and isinstance(value["_items"]["_preview"], list)
            )
        )
    )


def is_truncation(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and set(value) <= TRUNCATION_MARKERS
        and value.get("_truncated") is True
        and "_type" in value
        and "_preview" in value
    )


def envelopes(value: Any, path: tuple[Any, ...] = ()) -> list[tuple[tuple[Any, ...], dict[str, Any]]]:
    """Every reference envelope in ``value``, with its path."""
    if is_same_as(value) or is_extends(value) or is_list_extension(value):
        return [(path, value)]
    out: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    if isinstance(value, dict):
        for k, v in value.items():
            out.extend(envelopes(v, (*path, k)))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            out.extend(envelopes(v, (*path, i)))
    return out


_MISSING = object()


def walk(value: Any, path: list[Any]) -> Any:
    """The value at ``path`` (object keys and list indexes), or ``None``."""
    for step in path:
        if isinstance(step, str) and isinstance(value, dict) and step in value:
            value = value[step]
        elif type(step) is int:
            # A text reference names its logical message index even when the
            # previous span stores that message in a list extension's suffix.
            if is_list_extension(value):
                step -= value["_prefix_items"]
                value = value["_items"]
            if not isinstance(value, list) or not 0 <= step < len(value):
                return None
            value = value[step]
        else:
            return None
    return value


def _chars(value: Any, seen: set[int] | None = None) -> int:
    """About how much a resolved value holds: its strings' lengths. A resolved
    ``_same_as`` is the very object it names, so a value can share one object
    many times; ``seen`` counts each shared dict or list once, which is what it
    holds, and keeps the walk linear in the distinct objects."""
    if isinstance(value, str):
        return len(value)
    if not isinstance(value, (dict, list)):
        return 1
    if seen is None:
        seen = set()
    if id(value) in seen:
        return 0
    seen.add(id(value))
    if isinstance(value, dict):
        return sum(len(k) + _chars(v, seen) for k, v in value.items())
    return sum(_chars(v, seen) for v in value)


class Resolver:
    """Resolves the references among one trace's spans.

    ``spans`` are the trace's spans as ``GET /api/v1/traces/{id}`` returns them:
    each with ``span_id`` and its ``inputs``, ``outputs`` and ``attributes``. A
    reference may name any span of the trace, so the resolver holds every
    span's stored bodies. ``memo_chars`` caps the resolved values it keeps.
    """

    def __init__(self, spans: list[dict[str, Any]], *, memo_chars: int = DEFAULT_MEMO_CHARS) -> None:
        self._spans = {canonical(s["span_id"]): s for s in spans}
        self._memo: OrderedDict[tuple[str, str], Any] = OrderedDict()
        self._memo_sizes: dict[tuple[str, str], int] = {}
        self._memo_total = 0
        self._memo_cap = memo_chars
        self._busy: set[tuple[str, str]] = set()

    def memo_chars(self) -> int:
        """The characters the memo holds now."""
        return self._memo_total

    def field(self, span_id: str, field: str) -> Any:
        """One span's ``field`` with every reference in it resolved.
        Attributes hold no references and return as stored."""
        key = (canonical(span_id), field)
        if key in self._memo:
            self._memo.move_to_end(key)
            return self._memo[key]
        span = self._spans.get(key[0])
        if span is None or key in self._busy:
            return None
        value = span.get(field)
        if field == "attributes":
            return value
        self._busy.add(key)
        try:
            resolved = self.value(value)
        finally:
            self._busy.discard(key)
        self._remember(key, resolved)
        return resolved

    def _remember(self, key: tuple[str, str], value: Any) -> None:
        size = _chars(value)
        if size > self._memo_cap:
            return
        self._memo[key] = value
        self._memo_sizes[key] = size
        self._memo_total += size
        while self._memo_total > self._memo_cap:
            old, _ = self._memo.popitem(last=False)
            self._memo_total -= self._memo_sizes.pop(old)

    def target(self, ref: dict[str, Any]) -> Any:
        """The resolved value a reference names, or ``None``."""
        return walk(self.field(ref["span_id"], ref["field"]), ref["path"])

    def value(self, value: Any) -> Any:
        """``value`` with every reference in it resolved."""
        if is_same_as(value):
            ref = value["_same_as"]
            t = self.target(ref)
            if t is None:
                return _band(ref, None)
            if is_truncation(t):
                return _band(ref, t["_preview"])
            return t
        if is_extends(value) or is_list_extension(value):
            return self._extends(value)
        if isinstance(value, dict):
            return {k: self.value(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.value(v) for v in value]
        return value

    def _stored(self, ref: dict[str, Any]) -> Any:
        """The stored, unresolved value a reference names, or ``_MISSING``."""
        span = self._spans.get(canonical(ref["span_id"]))
        if span is None or ref["field"] == "attributes":
            return _MISSING
        found = walk(span.get(ref["field"]), ref["path"])
        return _MISSING if found is None else found

    def _extends(self, envelope: dict[str, Any]) -> Any:
        # Walk back along the chain through stored values until a base that is
        # not an _extends: a plain string, another envelope, or a resolved
        # value the memo holds. hops runs from the outermost envelope inward.
        items = is_list_extension(envelope)
        matches = is_list_extension if items else is_extends
        suffix_key = "_items" if items else "_suffix"
        hops: list[dict[str, Any]] = [envelope]
        seen: set[tuple[str, str, str]] = set()
        base: Any = _MISSING
        while True:
            ref = hops[-1]["_extends"]
            mark = (canonical(ref["span_id"]), ref["field"], repr(ref["path"]))
            if mark in seen:
                return _band(envelope["_extends"], self.value(envelope[suffix_key]))
            seen.add(mark)
            memo_key = (mark[0], mark[1])
            if memo_key in self._memo:
                self._memo.move_to_end(memo_key)
                base = walk(self._memo[memo_key], ref["path"])
                break
            stored = self._stored(ref)
            if stored is _MISSING:
                # The path may run through a reference higher up, or name a
                # span the trace lacks: resolve the base field whole.
                base = self.target(ref)
                break
            if (items and is_extends(stored)) or (not items and is_list_extension(stored)):
                return _band(envelope["_extends"], self.value(envelope[suffix_key]))
            if not matches(stored):
                base = self.value(stored)
                break
            hops.append(stored)
        if items:
            if not isinstance(base, list):
                return _band(envelope["_extends"], self.value(envelope["_items"]))
            # Trim before resolving. Each superseded item could itself extend
            # a long text chain, and the base is already resolved.
            result = base.copy()
            kept = len(base)
            for hop in reversed(hops):
                n = hop["_prefix_items"]
                if n > len(result):
                    return _band(envelope["_extends"], self.value(envelope["_items"]))
                del result[n:]
                kept = min(kept, n)
                added = hop["_items"]
                if isinstance(added, dict):
                    total = added.get("_total_items")
                    if hop is not envelope or type(total) is not int or total < len(added["_preview"]):
                        return _band(envelope["_extends"], self.value(envelope["_items"]))
                    result.extend(added["_preview"])
                    return {
                        "_truncated": True,
                        "_type": "list",
                        "_total_items": n + total,
                        "_shown_items": len(result),
                        "_preview": result[:kept] + self.value(result[kept:]),
                    }
                result.extend(added)
            return result[:kept] + self.value(result[kept:])
        # Each hop keeps the first _prefix_chars of the hop inside it. Check
        # every length from the base outward before building anything.
        if not isinstance(base, str):
            return _band(envelope["_extends"], self.value(envelope["_suffix"]))
        suffixes: list[Any] = []
        length = len(base)
        for hop in reversed(hops):
            suffix = self.value(hop["_suffix"])
            if hop["_prefix_chars"] > length:
                return _band(envelope["_extends"], self.value(envelope["_suffix"]))
            if hop is not envelope and not isinstance(suffix, str):
                return _band(envelope["_extends"], self.value(envelope["_suffix"]))
            suffixes.append(suffix)
            length = hop["_prefix_chars"] + (len(suffix) if isinstance(suffix, str) else 0)
        outer = suffixes[-1]
        # Build the outermost value's prefix forward: going inward, the chars
        # still needed shrink to each hop's _prefix_chars, and each hop adds
        # only the part of its suffix that survives every later cut.
        need = envelope["_prefix_chars"]
        parts: list[str] = []
        for hop, suffix in zip(hops[1:], reversed(suffixes[:-1])):
            n = hop["_prefix_chars"]
            if need > n:
                parts.append(suffix[: need - n])
                need = n
        parts.append(base[:need])
        prefix = "".join(reversed(parts))
        if isinstance(outer, str):
            return prefix + outer
        if is_truncation(outer) and outer["_type"] == "string":
            return {
                "_truncated": True,
                "_type": "string",
                "_size_chars": envelope["_prefix_chars"] + outer.get("_size_chars", 0),
                "_preview": prefix + outer["_preview"],
            }
        return _band(envelope["_extends"], outer)


def _band(ref: dict[str, Any], preview: Any) -> dict[str, Any]:
    return {"_truncated": True, "_type": "reference", "_ref_span_id": ref["span_id"], "_preview": preview}


def resolved_spans(spans: list[dict[str, Any]], *, memo_chars: int = DEFAULT_MEMO_CHARS) -> list[dict[str, Any]]:
    """Every span with its ``inputs`` and ``outputs`` resolved, in order."""
    r = Resolver(spans, memo_chars=memo_chars)
    return [
        {**s, "inputs": r.field(s["span_id"], "inputs"), "outputs": r.field(s["span_id"], "outputs")} for s in spans
    ]
