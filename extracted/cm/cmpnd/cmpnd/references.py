"""Reference envelopes: a span body that names a value an earlier span recorded.

A trace records the same prompt on several spans: the adapter renders the
messages, and the LM call receives them. Rather than store a second copy, the
SDK writes the later occurrence as a reference to the earlier one:

    {"_same_as": {"span_id": "<uuid>", "field": "outputs", "path": ["result"]}}

``field`` is ``inputs``, ``outputs`` or ``attributes``, and ``path`` walks object
keys (strings) and list indexes (integers) inside it. Like the truncation
envelope, a reference envelope carries only its marker keys, so serve can tell
it from a user object that happens to hold one of them.

A string that begins with a string an earlier span recorded is written as an
extension of it: the length of the shared prefix and what follows.

    {"_extends": {"span_id": "<uuid>", "field": "outputs", "path": ["result", 1, "content"]},
     "_prefix_chars": 71234, "_suffix": "=== Step 9 ===\\n..."}

``_prefix_chars`` counts code points, the unit a Python ``str`` indexes, and
the client slices the base by code point too. For a message list the client
takes the first ``_prefix_items`` elements and appends ``_items``.

An adapter's ``format`` span stores its rendered prompt in one of two shapes,
and references name text inside either:

* DSPy 3.4 and earlier render a list of ``{role, content}`` messages, stored at
  ``outputs.result``. The LM call receives the same list as ``inputs.messages``.
* lm15's typed ``Prompt`` stores ``outputs.system`` and ``outputs.messages``,
  where each message holds ``parts`` and each text part holds ``text``. The LM
  call receives both inside ``inputs.prompt``, an lm15 ``Request``.

A reference always names a span that ended before the referring span started,
so its base has already been exported when the reference is written. Clients
expand references on request.
"""

from __future__ import annotations

import json
from typing import Any

FIELDS = ("inputs", "outputs", "attributes")

# An extension must share at least this many code points with its base, and at
# least half of its own length: below that the envelope saves too little to be
# worth a hop on read.
MIN_PREFIX_CHARS = 1024


def ref(span_id: str, field: str, path: list[Any]) -> dict[str, Any]:
    """The location of a stored value: a span, one of its bodies, and a path into it."""
    if field not in FIELDS:
        raise ValueError(f"field must be one of {FIELDS}, not {field!r}")
    return {"span_id": span_id, "field": field, "path": list(path)}


def same_as(span_id: str, field: str, path: list[Any]) -> dict[str, Any]:
    """A value equal to the one stored at ``span_id``'s ``field`` under ``path``."""
    return {"_same_as": ref(span_id, field, path)}


def same_json(left: Any, right: Any) -> bool:
    """Compare serialized values without equating JSON booleans, integers and floats."""
    if left is right:
        return True
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_json(v, right[k]) for k, v in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(same_json(a, b) for a, b in zip(left, right))
    if isinstance(left, float):
        return repr(left) == repr(right)
    return left == right


def extend_messages(base: list[Any], messages: list[Any], base_ref: dict[str, Any]) -> dict[str, Any] | None:
    """Share an unchanged message prefix when it saves more than the envelope costs."""
    count = 0
    shared_chars = 0
    for old, new in zip(base, messages):
        if not same_json(old, new):
            break
        if shared_chars < 256:
            shared_chars += len(json.dumps(new, ensure_ascii=False))
        count += 1
    if shared_chars < 256:
        return None
    return {"_extends": base_ref, "_prefix_items": count, "_items": messages[count:]}


def common_prefix_chars(a: str, b: str) -> int:
    """The number of leading code points ``a`` and ``b`` share.

    A binary search over slice comparisons, so the character loop runs in C:
    prompts reach hundreds of kilobytes and a turn compares two of them.
    """
    lo, hi = 0, min(len(a), len(b))
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if a[:mid] == b[:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def extends(base: str, value: str, base_ref: dict[str, Any]) -> dict[str, Any] | None:
    """``value`` as an extension of ``base``, stored at ``base_ref``, or None.

    None when the shared prefix is shorter than ``MIN_PREFIX_CHARS`` or than half
    of ``value``; the caller then stores ``value`` in full.
    """
    n = common_prefix_chars(base, value)
    if n < MIN_PREFIX_CHARS or 2 * n < len(value):
        return None
    return {"_extends": base_ref, "_prefix_chars": n, "_suffix": value[n:]}


# The keys of a rendered prompt an LM call receives, in each shape: the list at
# ``outputs.result``, or the typed ``Prompt``'s two halves.
LIST_PROMPT_KEYS = ("result",)
TYPED_PROMPT_KEYS = ("system", "messages")


def prompt_keys(outputs: Any) -> tuple[str, ...]:
    """The keys of an adapter ``format`` span's outputs that hold its rendered prompt.

    Empty when ``outputs`` is neither shape, such as a custom adapter's output.
    """
    if not isinstance(outputs, dict):
        return ()
    if isinstance(outputs.get("result"), list):
        return LIST_PROMPT_KEYS
    if isinstance(outputs.get("messages"), list):
        return TYPED_PROMPT_KEYS
    return ()


def prompt_text_leaves(outputs: Any) -> list[tuple[tuple[str | int, ...], str]]:
    """Each text of a rendered prompt, with its path inside the adapter span's outputs.

    In the list shape, each message's string ``content``. In the typed shape, the
    ``system`` text and each message's text parts. A message or part of another
    form, such as an image, has no text leaf and is left out.
    """
    keys = prompt_keys(outputs)
    leaves: list[tuple[tuple[str | int, ...], str]] = []
    if keys == LIST_PROMPT_KEYS:
        for i, message in enumerate(outputs["result"]):
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                leaves.append((("result", i, "content"), content))
    elif keys == TYPED_PROMPT_KEYS:
        if isinstance(outputs.get("system"), str):
            leaves.append((("system",), outputs["system"]))
        for i, message in enumerate(outputs["messages"]):
            parts = message.get("parts") if isinstance(message, dict) else None
            for j, part in enumerate(parts if isinstance(parts, list) else []):
                text = part.get("text") if isinstance(part, dict) and part.get("type") == "text" else None
                if isinstance(text, str):
                    leaves.append((("messages", i, "parts", j, "text"), text))
    return leaves


def stored_prompt_path(outputs: Any, path: tuple[str | int, ...]) -> tuple[str | int, ...] | None:
    """Map a rendered text path to the stored suffix. A shared prefix lives in an earlier span."""
    messages = outputs.get("messages") if isinstance(outputs, dict) else None
    if path[0] == "messages" and isinstance(messages, dict) and "_prefix_items" in messages:
        index = path[1]
        if not isinstance(index, int) or index < messages["_prefix_items"]:
            return None
        return ("messages", "_items", index - messages["_prefix_items"], *path[2:])
    return path


def value_at(value: Any, path: tuple[str | int, ...]) -> Any:
    """The value under ``path``, or None when the path does not exist in ``value``."""
    for step in path:
        if isinstance(step, str) and isinstance(value, dict):
            value = value.get(step)
        elif isinstance(step, int) and isinstance(value, list) and 0 <= step < len(value):
            value = value[step]
        else:
            return None
    return value


def with_value_at(value: Any, path: tuple[str | int, ...], new: Any) -> Any:
    """A copy of ``value`` with ``new`` under ``path``.

    Only the dicts and lists along the path are copied; everything else is shared.
    """
    if not path:
        return new
    step, rest = path[0], path[1:]
    if isinstance(value, dict):
        return {**value, step: with_value_at(value[step], rest, new)}
    if not isinstance(step, int):
        raise TypeError(f"a list is indexed by an int, not {step!r}")
    copied = list(value)
    copied[step] = with_value_at(copied[step], rest, new)
    return copied


def resolves_in_full(value: Any) -> bool:
    """Whether a stored value holds its whole text: no truncation envelope inside it.

    A reference to such a value, or an extension of it, gives a reader the full
    value. An ``_extends`` envelope counts when its suffix survived; its base was
    itself checked when it was stored.
    """
    if isinstance(value, dict):
        if value.get("_truncated") is True:
            return False
        return all(resolves_in_full(v) for v in value.values())
    if isinstance(value, list):
        return all(resolves_in_full(v) for v in value)
    return True
