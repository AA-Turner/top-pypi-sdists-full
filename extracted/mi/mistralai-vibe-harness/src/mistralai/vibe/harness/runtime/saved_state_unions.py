"""Find the unions in saved state that ``validate_saved_state`` may read as the wrong member.

Tests run it on each saved state model (ADR 0050); production code does not call it.
It reads Pydantic's core schema (``__pydantic_core_schema__``), so a Pydantic upgrade
that changes that schema's shape shows up here first, as a failing test.
"""

from collections.abc import Iterator, Mapping
from typing import Any

from pydantic import BaseModel


def ambiguous_saved_unions(model: type[BaseModel]) -> list[tuple[str, str]]:
    """Name the union members in ``model`` that ``validate_saved_state`` may confuse.

    Each pair is two members of one union, or a member and ``dict``, that no
    field tells apart: no field both always save takes values only one accepts
    (a tag, the tag of a nested value, ``None`` against a value), and neither
    requires a field the other lacks. A field is always saved when it is required,
    or has a default that the dump keeps (no ``exclude`` or ``exclude_if``), as a
    defaulted tag does. Reading such a union while ignoring unknown fields can pick
    the wrong member (ADR 0050).
    """
    root = model.__pydantic_core_schema__
    refs: dict[str, Mapping[str, Any]] = {}
    for node in _schema_nodes(root):
        # A model's map of fields is a node too, and its field may be named ``ref``.
        if isinstance(node.get("ref"), str):
            refs[node["ref"]] = node

    def resolve(node: Mapping[str, Any]) -> Mapping[str, Any]:
        while node.get("type") in _SCHEMA_WRAPPERS:
            node = refs[node["schema_ref"]] if node["type"] == "definition-ref" else node["schema"]
        return node

    def members(node: Mapping[str, Any]) -> list[Mapping[str, Any]]:
        # The values a schema accepts, one alternative each: nested unions are flattened
        # and an optional value adds ``None``.
        node = resolve(node)
        if node["type"] == "union":
            return [m for choice in node["choices"] for m in members(_union_choice(choice))]
        if node["type"] == "tagged-union":
            return [m for choice in node["choices"].values() for m in members(choice)]
        if node["type"] == "nullable":
            return [*members(node["schema"]), _NONE_SCHEMA]
        return [node]

    def fields(node: Mapping[str, Any]) -> dict[str, tuple[bool, bool, Mapping[str, Any]]]:
        # Per field: required, always saved, schema.
        return {
            name: (
                field["schema"].get("type") != "default" and field.get("required", True),
                not field.get("serialization_exclude")
                and field.get("serialization_exclude_if") is None,
                field["schema"],
            )
            for name, field in resolve(node["schema"]).get("fields", {}).items()
        }

    def disjoint(left: Mapping[str, Any], right: Mapping[str, Any], depth: int) -> bool:
        if depth > _MAX_UNION_DEPTH:
            return False
        lefts, rights = members(left), members(right)
        if len(lefts) > 1 or len(rights) > 1:
            return all(disjoint(a, b, depth + 1) for a in lefts for b in rights)
        a, b = lefts[0], rights[0]
        if a["type"] == "literal" and b["type"] == "literal":
            return not set(a["expected"]) & set(b["expected"])
        if {a["type"], b["type"]} & {"none"}:
            return {a["type"], b["type"]} - {"none"} <= _NEVER_NONE_TYPES and a["type"] != b["type"]
        return a["type"] == "model" and b["type"] == "model" and apart(a, b, depth + 1)

    def apart(left: Mapping[str, Any], right: Mapping[str, Any], depth: int) -> bool:
        if left["cls"] is right["cls"]:
            return False
        left_fields, right_fields = fields(left), fields(right)
        if any(
            left_fields[name][1]
            and right_fields[name][1]
            and disjoint(left_fields[name][2], right_fields[name][2], depth)
            for name in left_fields.keys() & right_fields.keys()
        ):
            return True
        return any(
            required for name, (required, _, _) in left_fields.items() if name not in right_fields
        ) and any(
            required for name, (required, _, _) in right_fields.items() if name not in left_fields
        )

    found: set[tuple[str, str]] = set()
    for node in _schema_nodes(root, refs):
        if node.get("type") != "union":
            continue
        choices = members(node)
        models = [choice for choice in choices if choice["type"] == "model"]
        if models and any(choice["type"] == "dict" for choice in choices):
            found.update((choice["cls"].__name__, "dict") for choice in models)
        for index, left in enumerate(models):
            for right in models[index + 1 :]:
                if not apart(left, right, 0):
                    found.add((left["cls"].__name__, right["cls"].__name__))
    return sorted(found)


_SCHEMA_WRAPPERS = frozenset(
    {
        "definition-ref",
        "definitions",
        "default",
        "function-before",
        "function-after",
        "function-wrap",
    }
)
_MAX_UNION_DEPTH = 6
_NONE_SCHEMA: Mapping[str, Any] = {"type": "none"}
# Schema types that never accept ``None``; an ``Any`` or a plain validator may.
_NEVER_NONE_TYPES = frozenset(
    {"str", "int", "float", "bool", "literal", "enum", "uuid", "model", "list", "dict", "tuple"}
)


def _union_choice(choice: Any) -> Mapping[str, Any]:
    return choice[0] if isinstance(choice, tuple | list) else choice


def _schema_nodes(
    root: Any, refs: Mapping[str, Mapping[str, Any]] | None = None
) -> Iterator[Mapping[str, Any]]:
    seen: set[int] = set()
    pending = [root]
    while pending:
        node = pending.pop()
        if isinstance(node, Mapping):
            if id(node) in seen:
                continue
            seen.add(id(node))
            yield node
            if refs is not None and node.get("type") == "definition-ref":
                pending.append(refs[node["schema_ref"]])
            pending.extend(node.values())
        elif isinstance(node, list | tuple):
            pending.extend(node)


__all__ = ["ambiguous_saved_unions"]
