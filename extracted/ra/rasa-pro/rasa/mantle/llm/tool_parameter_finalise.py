"""Inline ``$defs`` and close objects in the schema Pydantic derives.

Structured annotations are delegated to Pydantic. Its output refers to shared
definitions and leaves some objects open, so this module rewrites it into the
self-contained, closed form the tool schema needs.
"""

from __future__ import annotations

from typing import Any

from pydantic import PydanticUserError, TypeAdapter

# Keywords whose value is data to keep as written, not a schema to rewrite.
_VALUE_KEYWORDS = frozenset({"default", "const", "enum", "examples"})
_SUBSCHEMA_KEYWORDS = ("items", "additionalProperties")
_SUBSCHEMA_LIST_KEYWORDS = ("anyOf", "allOf", "prefixItems")
_DEFINITIONS_PREFIX = "#/$defs/"
_REF_TEMPLATE = _DEFINITIONS_PREFIX + "{model}"
# Inlining copies a model once per place it is used, so models that reuse
# models grow the schema exponentially. The schema is sent on every LLM call.
MAX_INLINED_REFERENCES = 256
_TYPED_DICT_VERSION_ERROR_CODE = "typed-dict-version"


class UnschemableAnnotationError(Exception):
    """Raised when an annotation has no finite JSON schema, such as a recursive type."""


def structured_json_schema(annotation: Any) -> dict[str, Any]:
    """Return the inlined JSON schema of a structured annotation.

    Raises:
        UnschemableAnnotationError: If Pydantic cannot build the schema, or the
            schema refers back to itself.
    """
    try:
        schema = TypeAdapter(annotation).json_schema(ref_template=_REF_TEMPLATE)
    except PydanticUserError as exc:
        raise UnschemableAnnotationError(_user_error_reason(exc)) from exc
    definitions = schema.pop("$defs", {})
    return _finalise_schema(_Inliner(definitions).inline(schema))


def _user_error_reason(error: PydanticUserError) -> str:
    if error.code == _TYPED_DICT_VERSION_ERROR_CODE:
        return (
            "`typing.TypedDict` is not supported before Python 3.12; "
            "import `TypedDict` from `typing_extensions` instead"
        )
    return str(error)


def _finalise_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Close every object, and leave only ``anyOf`` as the way to say "one of".

    Pydantic leaves ``additionalProperties`` unset for a ``TypedDict``, which
    would accept any extra key. An object that already declares its own value
    schema (``dict[str, T]``) has no ``properties`` and is left alone.

    A discriminated union is ``oneOf`` plus a ``discriminator`` whose mapping
    names ``$defs`` that were inlined away. Providers' strict modes accept
    ``anyOf`` but not ``oneOf``, and for a union tagged by a constant the two
    mean the same, so the union becomes ``anyOf`` and the discriminator goes.
    """
    finalised = dict(schema)
    finalised.pop("discriminator", None)
    if "oneOf" in finalised:
        finalised["anyOf"] = finalised.pop("oneOf")
    if finalised.get("type") == "object" and "properties" in finalised:
        finalised.setdefault("additionalProperties", False)
    properties = finalised.get("properties")
    if isinstance(properties, dict):
        finalised["properties"] = {
            name: _finalise_schema(sub) for name, sub in properties.items()
        }
    for key in _SUBSCHEMA_KEYWORDS:
        if isinstance(finalised.get(key), dict):
            finalised[key] = _finalise_schema(finalised[key])
    for key in _SUBSCHEMA_LIST_KEYWORDS:
        if isinstance(finalised.get(key), list):
            finalised[key] = [_finalise_schema(option) for option in finalised[key]]
    return finalised


class _Inliner:
    """Replace every ``$ref`` with the definition it names, within a budget."""

    def __init__(self, definitions: dict[str, Any]) -> None:
        self._definitions = definitions
        self._expanded = 0

    def inline(self, node: Any, expanding: tuple[str, ...] = ()) -> Any:
        if isinstance(node, list):
            return [self.inline(item, expanding) for item in node]
        if not isinstance(node, dict):
            return node
        reference = node.get("$ref")
        if isinstance(reference, str):
            return self._expand(reference, node, expanding)
        inlined: dict[str, Any] = {}
        for key, value in node.items():
            if key == "title" and isinstance(value, str):
                # Pydantic's own ``title`` keyword, not a property or a value.
                continue
            if key in _VALUE_KEYWORDS:
                inlined[key] = value
            elif key == "properties" and isinstance(value, dict):
                # Property names are not keywords, so ``default`` or ``title``
                # here names a property whose schema is still to be inlined.
                inlined[key] = {
                    name: self.inline(sub, expanding) for name, sub in value.items()
                }
            else:
                inlined[key] = self.inline(value, expanding)
        return inlined

    def _expand(
        self, reference: str, node: dict[str, Any], expanding: tuple[str, ...]
    ) -> dict[str, Any]:
        name = reference.removeprefix(_DEFINITIONS_PREFIX)
        if name in expanding or name not in self._definitions:
            raise UnschemableAnnotationError(f"unresolvable reference {reference!r}")
        self._expanded += 1
        if self._expanded > MAX_INLINED_REFERENCES:
            raise UnschemableAnnotationError(
                f"the schema repeats nested models more than "
                f"{MAX_INLINED_REFERENCES} times, which would bloat every LLM call"
            )
        resolved = self.inline(self._definitions[name], (*expanding, name))
        siblings = {key: value for key, value in node.items() if key != "$ref"}
        return {**resolved, **self.inline(siblings, expanding)}
