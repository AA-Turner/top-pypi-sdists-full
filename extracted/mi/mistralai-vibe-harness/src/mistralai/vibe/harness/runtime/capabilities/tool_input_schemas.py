"""Read a tool's input schema as Core does, and keep the object part Core takes.

Core registers a tool only when its input schema's top-level type is ``object``. The MCP plugin,
Session restore and the Agents SDK's tool declarations read a schema here.
"""

import json
import re
from typing import cast

from pydantic import JsonValue

from ...core import protocol as core_protocol
from .models import SessionMaterialization


def type_is_not_object(schema: JsonValue) -> bool:
    """Whether a tool's input schema sets top-level types other than ``object``, as Core reads it.

    A tool call's arguments are an object, and the MCP specification requires a tool's
    ``inputSchema`` to have ``"type": "object"``: Core refuses such a tool, and the Runtime
    leaves it out when an MCP server lists it. The types come from ``type``, from the branches
    of an ``anyOf`` or ``oneOf`` (also nested), and from a local ``$ref`` (``#/…``), which is
    read in place of the keywords next to it. A schema that sets no type, such as ``{}``,
    passes, and so does a ``$ref`` that does not resolve in the schema.
    """

    types = _TopLevelTypes(schema).of(schema)
    return types is not None and types != ["object"]


_MAX_REF_DEPTH = 32
"""A ``$ref`` chain longer than this sets no type."""

_MISSING = object()

_ARRAY_INDEX = re.compile(r"0|[1-9][0-9]*")


class _TopLevelTypes:
    """The types a schema allows at its top level, sorted, or ``None`` when it sets none.

    Each local ``$ref`` target is read once, so a schema that refers to the same target
    many times, as an ``anyOf`` of two ``$ref`` per level does, takes time in its size, not
    exponential in its depth. A ``$ref`` to a target that is being read is a cycle, and sets
    no type. The branches of an ``anyOf`` or ``oneOf`` are read until the first one that
    sets no type.
    """

    def __init__(self, root: JsonValue) -> None:
        self._root = root
        self._reading: list[str] = [""]
        self._read: dict[str, list[str] | None] = {}

    def of(self, schema: JsonValue) -> list[str] | None:
        if not isinstance(schema, dict):
            return None
        if "$ref" in schema:
            return self._of_ref(schema["$ref"])
        match schema.get("type"):
            case str(name):
                types: set[str] | None = {name}
            case list(names) if names:
                types = {name if isinstance(name, str) else "" for name in names}
            case _:
                types = None
        for keyword in ("anyOf", "oneOf"):
            branches = schema.get(keyword)
            if not isinstance(branches, list) or not branches:
                continue
            union: set[str] = set()
            for branch in branches:
                found = self.of(branch)
                if found is None:
                    break
                union.update(found)
            else:
                types = union if types is None else types & union
        return None if types is None else sorted(types)

    def _of_ref(self, reference: JsonValue) -> list[str] | None:
        if not isinstance(reference, str) or not reference.startswith("#"):
            return None
        pointer = reference[1:]
        if pointer in self._reading or len(self._reading) > _MAX_REF_DEPTH:
            return None
        if pointer in self._read:
            return self._read[pointer]
        target = _resolve_pointer(self._root, pointer)
        self._reading.append(pointer)
        try:
            types = None if target is _MISSING else self.of(cast(JsonValue, target))
        finally:
            self._reading.pop()
        self._read[pointer] = types
        return types


def _resolve_pointer(root: JsonValue, pointer: str) -> object:
    """The value at a JSON Pointer in ``root``, or ``_MISSING``."""

    if not pointer:
        return root
    if not pointer.startswith("/"):
        return _MISSING
    node: object = root
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and token in node:
            node = cast(dict[str, object], node)[token]
        elif (
            isinstance(node, list)
            and _ARRAY_INDEX.fullmatch(token)
            and int(token) < len(cast(list[object], node))
        ):
            node = cast(list[object], node)[int(token)]
        else:
            return _MISSING
    return node


def narrow_input_schema_to_object(
    tool_name: str, schema: JsonValue
) -> tuple[JsonValue, str | None]:
    """A tool input schema narrowed to its object part, and a warning, for a layer where tools are
    declared and a tool should still run.

    ``{"type": ["object", "null"]}`` becomes ``{"type": "object"}``, and an ``anyOf`` or ``oneOf``
    keeps only the branches that allow an object. A tool call's arguments are always an object,
    so the tool only loses shapes the model could never send. The warning names the tool and the
    types dropped, which are deprecated, and is ``None`` when the schema is returned as is: Core
    takes it, it has no object part, or a local ``$ref`` allows an object and other types (the
    target is not rewritten). Core still refuses the last two.
    """

    if not isinstance(schema, dict) or not type_is_not_object(schema):
        return schema, None
    dropped: set[str] = set()
    part = _ObjectPart(schema, dropped).of(schema)
    if part is _NO_OBJECT or part is _MIXED or not isinstance(part, dict):
        return schema, None
    narrowed = cast(dict[str, JsonValue], part)
    if "type" not in narrowed:
        narrowed = {"type": "object", **narrowed}
    if type_is_not_object(narrowed):
        return schema, None
    allowed = ", ".join(sorted(name for name in dropped if name)) or "other types"
    return narrowed, (
        f"tool {json.dumps(tool_name)}: input schema also allows {allowed}; "
        "that part is deprecated and dropped: the model can only send an object"
    )


_NO_OBJECT = object()
_MIXED = object()


class _ObjectPart:
    """The object part of a schema node: the node with only its object types and branches,
    ``_NO_OBJECT`` when it allows no object, or ``_MIXED`` when a local ``$ref`` allows an object
    and other types."""

    def __init__(self, root: JsonValue, dropped: set[str]) -> None:
        self._types = _TopLevelTypes(root)
        self._dropped = dropped

    def of(self, schema: JsonValue) -> object:
        if not isinstance(schema, dict):
            return schema
        if "$ref" in schema:
            types = self._types.of(schema)
            if types is None:
                return schema
            if "object" not in types:
                return self._drop(types)
            return schema if types == ["object"] else _MIXED
        narrowed: dict[str, JsonValue] = dict(schema)
        match schema.get("type"):
            case str(name):
                names: list[str] | None = [name]
            case list(listed) if listed:
                names = [name if isinstance(name, str) else "" for name in listed]
            case _:
                names = None
        if names is not None:
            if "object" not in names:
                return self._drop(names)
            if others := [name for name in names if name != "object"]:
                self._dropped.update(others)
                narrowed["type"] = "object"
        for keyword in ("anyOf", "oneOf"):
            branches = schema.get(keyword)
            if not isinstance(branches, list) or not branches:
                continue
            kept: list[JsonValue] = []
            for branch in branches:
                part = self.of(branch)
                if part is _MIXED:
                    return _MIXED
                if part is not _NO_OBJECT:
                    kept.append(cast(JsonValue, part))
            if not kept:
                return _NO_OBJECT
            narrowed[keyword] = kept
        return narrowed

    def _drop(self, types: list[str]) -> object:
        self._dropped.update(types)
        return _NO_OBJECT


# TODO: remove once no Session saved by 1.1.0 or earlier needs restoring.
def with_stored_tools_taking_objects(
    materialization: SessionMaterialization,
) -> SessionMaterialization:
    """``materialization`` with each tool whose input schema Core now refuses restricted to
    objects.

    A Session saved by an earlier release can hold a tool with such a schema, such as an app's
    tool with ``{"type": ["object", "null"]}``. Restricted, it accepts the same objects and Core
    registers it, so the Session resumes and the tool's calls run as before.
    """

    if not any(
        type_is_not_object(tool.input_schema)
        for group in materialization.core_capabilities.tool_groups
        for tool in group.tools
    ):
        return materialization
    capabilities = materialization.core_capabilities.model_copy(deep=True)
    for group in capabilities.tool_groups:
        for tool in group.tools:
            if type_is_not_object(tool.input_schema):
                tool.input_schema = cast(
                    dict[str, JsonValue], taking_objects_only(tool.input_schema)
                )
    return materialization.model_copy(update={"core_capabilities": capabilities})


def keeping_stored_tools_taking_objects(
    tool_groups: list[core_protocol.ToolGroupDefinition],
    previous: SessionMaterialization | None,
) -> list[core_protocol.ToolGroupDefinition]:
    """``tool_groups`` with each tool that ``previous`` restricted to objects on restore
    restricted again, so a later revision of the Session still registers it."""

    if previous is None:
        return tool_groups
    stored = {
        (group.name, tool.name): tool.input_schema
        for group in previous.core_capabilities.tool_groups
        for tool in group.tools
    }
    for group in tool_groups:
        for tool in group.tools:
            schema = stored.get((group.name, tool.name))
            if (
                schema is not None
                and type_is_not_object(tool.input_schema)
                and schema == taking_objects_only(tool.input_schema)
            ):
                tool.input_schema = schema
    return tool_groups


def taking_objects_only(schema: JsonValue) -> JsonValue:
    """``schema`` restricted to objects, so Core registers it.

    It accepts the same objects as ``schema``, which sits under ``allOf``. Its local references
    (``#`` and ``#/…``) move there with it: ``#/$defs/Name`` becomes ``#/allOf/0/$defs/Name``,
    so each one finds its target. Its ``$schema`` stays at the root, where a validator reads the
    dialect: under ``allOf`` it would be ignored, and the rest read in another dialect.
    """

    if isinstance(schema, dict) and "$schema" in schema:
        rest = {keyword: value for keyword, value in schema.items() if keyword != "$schema"}
        return {
            "$schema": schema["$schema"],
            "type": "object",
            "allOf": [_with_local_refs_under(rest, "/allOf/0")],
        }
    return {"type": "object", "allOf": [_with_local_refs_under(schema, "/allOf/0")]}


# The keywords whose values are maps of names to schemas: a name there is not a keyword.
_SCHEMA_MAPS = frozenset(
    {"properties", "patternProperties", "definitions", "$defs", "dependencies"}
)
# The keywords whose values are data, not schemas: a ``$ref`` there is a value.
_DATA_KEYWORDS = frozenset({"const", "enum", "default", "examples"})


def _with_local_refs_under(schema: JsonValue, pointer: str, *, names: bool = False) -> JsonValue:
    """``schema`` with each local ``$ref`` in it moved under ``pointer``.

    ``names`` says that ``schema`` maps names to schemas, such as the value of ``properties``. A
    subschema with its own ``$id`` is a document of its own, against which its references
    resolve, so it is kept as it is. Next to a ``$ref``, draft 7 ignores ``$id`` as any other
    keyword, so that ``$ref`` resolves against the outer document and moves.
    """

    if isinstance(schema, list):
        return [_with_local_refs_under(item, pointer) for item in schema]
    if not isinstance(schema, dict):
        return schema
    if names:
        return {name: _with_local_refs_under(value, pointer) for name, value in schema.items()}
    own_id = schema.get("$id")
    if isinstance(own_id, str) and not own_id.startswith("#") and "$ref" not in schema:
        return schema
    moved: dict[str, JsonValue] = {}
    for keyword, value in schema.items():
        if (
            keyword == "$ref"
            and isinstance(value, str)
            and (value == "#" or value.startswith("#/"))
        ):
            moved[keyword] = f"#{pointer}{value[1:]}"
        elif keyword in _DATA_KEYWORDS:
            moved[keyword] = value
        else:
            moved[keyword] = _with_local_refs_under(value, pointer, names=keyword in _SCHEMA_MAPS)
    return moved


__all__ = [
    "keeping_stored_tools_taking_objects",
    "narrow_input_schema_to_object",
    "taking_objects_only",
    "type_is_not_object",
    "with_stored_tools_taking_objects",
]
