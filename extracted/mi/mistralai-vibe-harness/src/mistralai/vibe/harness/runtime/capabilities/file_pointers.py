"""Rewrite base64 tool input fields to sandbox file path pointers.

MCP servers tag file input fields with JSON Schema ``contentEncoding: "base64"``
plus a ``maxLength`` bound. This module rewrites such a field to a ``file_path``
string parameter so the model never sees or emits base64. At execution time a
host with file-input resolution reads the file and injects the base64 bytes into
the original field name.

The rewrite is schema-driven: no per-tool lookup table. Any tool whose input
schema has exactly one bounded, base64-tagged property gets the same treatment.
"""

import re
import string
from dataclasses import dataclass
from typing import Any

from pydantic import Field, JsonValue

from ...core.protocol import JsonSchema
from ..model import RuntimeModel

FILE_PATH_FIELD = "file_path"

FILE_PATH_PROPERTY: dict[str, Any] = {
    "type": "string",
    "description": (
        "Sandbox path of the file to upload, for example "
        "/workspace/report.xlsx. The file's bytes are sent unchanged."
    ),
}

# Top-level JSON Schema keys that `detect_file_input` handles or that cannot constrain a
# rewritten property name. Any other top-level keyword (such as `oneOf`, `anyOf`, `allOf`,
# `if`/`then`/`else`, `dependentRequired`, `dependencies`, or `$defs`) that still names the
# original base64 field fails closed so Core's validator never rejects `file_path` calls.
_HANDLED_TOP_LEVEL_KEYS = frozenset(
    {
        "properties",
        "required",
        "description",
        "type",
        "title",
        "additionalProperties",
        "$schema",
        "$id",
    }
)

# Name-based schema constraints can reject or alter `file_path` without spelling the old field.
_NAME_CONSTRAINING_TOP_LEVEL_KEYS = frozenset({"propertyNames", "patternProperties"})


def rewrite_field_references(text: str, field: str) -> str:
    """Replace standalone occurrences of ``field`` with ``file_path``."""
    return re.sub(rf"\b{re.escape(field)}\b", FILE_PATH_FIELD, text)


class FileInputPointer(RuntimeModel):
    """Metadata for resolving a ``file_path`` tool argument to base64 bytes.

    Carried from the tool adapter to the activity that invokes the gateway.
    The activity reads the file from the sandbox (bounded by ``max_bytes``),
    base64-encodes it, and replaces ``file_path`` with ``field: <base64>``
    before calling the gateway.
    """

    field: str
    """The original base64 field name (e.g. ``base64_content``)."""
    max_bytes: int = Field(gt=0)
    """Maximum file size in bytes, derived from the schema's ``maxLength``."""


class FileInputCard:
    """The result of detecting a base64 file input in a tool schema."""

    def __init__(self, rewritten_schema: dict[str, Any], field: str, max_bytes: int) -> None:
        self.rewritten_schema = rewritten_schema
        self.field = field
        self.max_bytes = max_bytes

    def to_pointer(self) -> FileInputPointer:
        return FileInputPointer(field=self.field, max_bytes=self.max_bytes)

    def rewrite_description(self, description: str) -> str:
        return rewrite_field_references(description, self.field)


def remap_null_file_input(
    arguments: dict[str, JsonValue], pointer: FileInputPointer | None
) -> dict[str, JsonValue]:
    """Map an explicit ``file_path: None`` back to ``<pointer.field>: None``.

    Nullable base64 properties keep nullability when rewritten to ``file_path``, so
    dual-mode tools still accept explicit nulls without provisioning a sandbox or
    forwarding an unknown ``file_path`` key to the MCP server.
    """
    if (
        pointer is None
        or FILE_PATH_FIELD not in arguments
        or arguments[FILE_PATH_FIELD] is not None
    ):
        return arguments
    remapped = dict(arguments)
    del remapped[FILE_PATH_FIELD]
    remapped[pointer.field] = None
    return remapped


# Keywords that annotate a value without constraining it: JSON Schema 2020-12 Core § 8.3
# (`$comment`), Validation § 7 (`format`, by default), § 8 (`content*`) and § 9 (meta-data).
# Keys starting with `x-` are extensions, which a validator also ignores.
_ANNOTATION_KEYS = frozenset(
    {
        "title",
        "description",
        "default",
        "examples",
        "deprecated",
        "readOnly",
        "writeOnly",
        "$comment",
        "format",
        "contentEncoding",
        "contentMediaType",
        "contentSchema",
    }
)
_RULE_KEYS = frozenset({"type", "maxLength", "minLength", "pattern"})
_BRANCH_KEYS = _RULE_KEYS | _ANNOTATION_KEYS
_PROPERTY_KEYS = _BRANCH_KEYS | {"anyOf"}

# What a schema object with no `type` keyword allows, among the types a base64 value has.
_ANY_STRING_OR_NULL = frozenset({"string", "null"})
# Any non-empty file encodes to at least 4 characters.
_MIN_ENCODED_LENGTH = 4
_BASE64_ALPHABET = string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
# Standard base64 strings that a `pattern` must accept, at the shortest length an encoded
# file has: one per padding form, every character of the alphabet, and encodings with no
# letter or digit (`pattern` matches anywhere in the value, so each needs its own sample).
_BASE64_SAMPLES = (
    "AA==",
    "ABA=",
    "++++",
    "////",
    *(_BASE64_ALPHABET[start : start + 4] for start in range(0, len(_BASE64_ALPHABET), 4)),
)


@dataclass(frozen=True, slots=True)
class _Base64Property:
    """The rules a base64 property puts on its value, read together."""

    max_length: int
    nullable: bool


@dataclass(frozen=True, slots=True)
class _StringRules:
    """What one schema object allows: its types among string and null, and its length
    bound on a string (None: unbounded)."""

    types: frozenset[str]
    max_length: int | None


def _read_base64_property(prop: dict[str, Any]) -> _Base64Property | None:
    """Read a base64 property's length bound and null rule, or None when it has a rule
    this module does not map to ``file_path``.

    Sibling keywords constrain the value together, and ``anyOf`` lets it pass any one
    branch: the bound is the smaller of the property's own and the largest branch's, and
    ``null`` passes only when both allow it. A property with any other rule keeps its
    base64 schema: the model is never told a size limit or a null rule that differs from
    what the server accepts.
    """
    if not _is_mapped(prop, _PROPERTY_KEYS) or not prop.keys() & {"type", "anyOf"}:
        return None
    own = _read_string_rules(prop)
    if own is None:
        return None
    rules = own
    if "anyOf" in prop:
        branches = _read_any_of(prop["anyOf"])
        if branches is None:
            return None
        rules = _StringRules(
            types=own.types & branches.types,
            max_length=_smaller(own.max_length, branches.max_length),
        )
    if "string" not in rules.types or rules.max_length is None:
        return None
    return _Base64Property(max_length=rules.max_length, nullable="null" in rules.types)


def _read_any_of(branches: object) -> _StringRules | None:
    """What an ``anyOf`` of string and null branches allows, or None for any other
    branch. A value passes one branch, so the bound is the largest branch's."""
    if not isinstance(branches, list) or not branches:
        return None
    types: set[str] = set()
    string_bounds: list[int] = []
    unbounded = False
    for branch in branches:
        if not isinstance(branch, dict) or not _is_mapped(branch, _BRANCH_KEYS):
            return None
        rules = _read_string_rules(branch)
        if rules is None:
            return None
        types |= rules.types
        if "string" not in rules.types:
            continue
        if rules.max_length is None:
            unbounded = True
        else:
            string_bounds.append(rules.max_length)
    max_length = None if unbounded or not string_bounds else max(string_bounds)
    return _StringRules(types=frozenset(types), max_length=max_length)


def _read_string_rules(schema: dict[str, Any]) -> _StringRules | None:
    """The rules one schema object's own keywords put on a base64 value, or None for a
    rule a base64 encoding of a non-empty file might not meet."""
    types = _string_or_null_types(schema["type"]) if "type" in schema else _ANY_STRING_OR_NULL
    if types is None:
        return None
    max_length: int | None = None
    if "maxLength" in schema:
        max_length = _length_bound(schema["maxLength"])
        if max_length is None:
            return None
    if "minLength" in schema:
        min_length = _length_bound(schema["minLength"])
        if min_length is None or min_length > _MIN_ENCODED_LENGTH:
            return None
    if "pattern" in schema and not _matches_base64(schema["pattern"]):
        return None
    return _StringRules(types=types, max_length=max_length)


def _is_mapped(schema: dict[str, Any], keys: frozenset[str]) -> bool:
    return all(key in keys or key.startswith("x-") for key in schema)


def _matches_base64(pattern: object) -> bool:
    """Whether a ``pattern`` accepts each padding form and each character of standard
    base64. A length limit inside the pattern is not checked: ``maxLength`` bounds the
    value."""
    if not isinstance(pattern, str):
        return False
    try:
        compiled = re.compile(pattern)
    except re.error:
        return False
    return all(compiled.search(sample) for sample in _BASE64_SAMPLES)


def _string_or_null_types(declared: object) -> frozenset[str] | None:
    """The types a ``type`` keyword allows, when it allows only string and null; any
    other value gives None."""
    listed: list[object] = declared if isinstance(declared, list) else [declared]
    names: set[str] = set()
    for name in listed:
        if not isinstance(name, str) or name not in ("string", "null"):
            return None
        names.add(name)
    return frozenset(names) if names else None


def _length_bound(value: object) -> int | None:
    # bool is an int subclass, but a boolean is not a length.
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _smaller(first: int | None, second: int | None) -> int | None:
    bounds = [bound for bound in (first, second) if bound is not None]
    return min(bounds) if bounds else None


def _build_file_path_property(original: dict[str, Any], *, nullable: bool) -> dict[str, Any]:
    if not nullable:
        return dict(FILE_PATH_PROPERTY)
    rewritten: dict[str, Any] = {
        "anyOf": [{"type": "string"}, {"type": "null"}],
        "description": FILE_PATH_PROPERTY["description"],
    }
    if "default" in original and original["default"] is None:
        rewritten["default"] = None
    return rewritten


def _references_field(node: object, pattern: re.Pattern[str], field: str) -> bool:
    if isinstance(node, str):
        return node == field or bool(pattern.search(node))
    if isinstance(node, list):
        return any(_references_field(item, pattern, field) for item in node)
    if isinstance(node, dict):
        return any(
            key == field or _references_field(value, pattern, field) for key, value in node.items()
        )
    return False


def detect_file_input(input_schema: JsonSchema) -> FileInputCard | None:
    """Detect a base64 file input and produce the rewritten schema.

    Returns a ``FileInputCard`` when the schema has exactly one property tagged
    ``contentEncoding: "base64"`` with a ``maxLength`` bound of at least 4 (at the top
    level or inside ``anyOf`` string branches: the smaller of the property's bound and
    its largest branch's applies). Returns ``None`` when there is no such property,
    more than one, the property has a rule ``_read_base64_property`` does not model,
    the bound is below 4 (the derived ``max_bytes`` would be 0, which
    ``FileInputPointer`` refuses), the schema already has a ``file_path`` property
    (collision guard), or any unhandled top-level schema keyword (such as ``oneOf``,
    ``anyOf``, ``allOf``, ``if``/``then``, or ``dependentRequired``) still references
    the base64 field.

    The rewritten schema replaces the base64 property with ``file_path`` (preserving
    nullability), rewrites top-level and sibling descriptions that reference the old
    field name, and remaps the ``required`` array. ``max_bytes`` is derived from
    the bound as ``3 * (maxLength // 4)`` — the largest byte count whose base64
    encoding fits within the ``maxLength`` character limit.
    """
    if not isinstance(input_schema, dict):
        return None
    properties = input_schema.get("properties")
    if not isinstance(properties, dict):
        return None
    if FILE_PATH_FIELD in properties:
        return None
    if _NAME_CONSTRAINING_TOP_LEVEL_KEYS.intersection(input_schema):
        return None

    candidates: list[tuple[str, _Base64Property, dict[str, Any]]] = []
    for field, prop in properties.items():
        if not isinstance(prop, dict):
            continue
        if prop.get("contentEncoding") != "base64":
            continue
        rules = _read_base64_property(prop)
        # A bound below 4 derives max_bytes 0, which FileInputPointer refuses: fail
        # closed to the original schema.
        if rules is None or rules.max_length < 4:
            continue
        candidates.append((field, rules, prop))

    if len(candidates) != 1:
        return None
    field, rules, original_prop = candidates[0]
    # Largest n such that 4 * ceil(n/3) <= max_length. Since base64 output
    # is always a multiple of 4, this is 3 * floor(max_length / 4).
    max_bytes = 3 * (rules.max_length // 4)

    field_pattern = re.compile(rf"\b{re.escape(field)}\b")
    for key, value in input_schema.items():
        if key not in _HANDLED_TOP_LEVEL_KEYS and _references_field(value, field_pattern, field):
            return None

    # Remove the base64 property, rewrite sibling descriptions.
    new_properties: dict[str, Any] = {}
    for name, prop in properties.items():
        if name == field:
            continue
        if isinstance(prop, dict) and isinstance(prop.get("description"), str):
            new_properties[name] = {
                **prop,
                "description": rewrite_field_references(prop["description"], field),
            }
        else:
            new_properties[name] = prop
    new_properties[FILE_PATH_FIELD] = _build_file_path_property(
        original_prop, nullable=rules.nullable
    )

    new_schema: dict[str, Any] = {**input_schema, "properties": new_properties}
    if isinstance(new_schema.get("description"), str):
        new_schema["description"] = rewrite_field_references(new_schema["description"], field)
    required = input_schema.get("required")
    if isinstance(required, list):
        new_schema["required"] = [FILE_PATH_FIELD if name == field else name for name in required]

    return FileInputCard(rewritten_schema=new_schema, field=field, max_bytes=max_bytes)
