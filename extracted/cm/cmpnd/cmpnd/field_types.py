"""A DSPy field's type, as two facts read once from its live annotation.

Every reader of a program's fields gets its types from here: the trace callback,
the deploy request, and the worker's kernel when it inspects a deployed program.

- ``annotation`` is how DSPy spells the type in the prompt it builds, such as
  ``str``, ``list[Diagnosis]`` or ``Literal['yes', 'no']``.
- ``schema`` is the JSON Schema pydantic generates for the type, the same
  schema DSPy shows the model for a structured output field. A pydantic model, a
  dataclass, a ``TypedDict`` or an ``Enum`` is a named definition that the
  schema references as ``#/$defs/<name>``, and pydantic records the class name in
  the definition's ``title``.

:func:`describe` generates the schemas of one program's fields together, so a
class two fields share is one definition and two classes with the same name get
two. A type pydantic cannot describe, or an annotation that names nothing
importable, gets the empty schema ``{}``, which accepts any value. Nothing here
guesses a type.

pydantic and DSPy are imported inside the functions, because the trace callback
imports this module and must import on the standard library alone.
"""

from __future__ import annotations

import json
import types
import typing
import weakref
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

#: Where a field schema points for a named definition. :attr:`FieldTypes.definitions`
#: holds the definitions under these names.
REF_PREFIX = "#/$defs/"
_REF_TEMPLATE = REF_PREFIX + "{model}"


class Durable:
    """Mark an outer DSPy output with Annotated[T, cmpnd.Durable] to retain it after result expiry."""


def output_metadata(field: Any) -> dict[str, Any]:
    """Schema keywords declared on an output field rather than its value type."""
    keywords: dict[str, Any] = {}
    if any(marker is Durable for marker in field.metadata):
        keywords["x-cmpnd-durable"] = True
    media_type = (field.json_schema_extra or {}).get("contentMediaType")
    if isinstance(media_type, str):
        keywords["contentMediaType"] = media_type
    return keywords


@dataclass(frozen=True)
class FieldType:
    """One field's type: DSPy's spelling and pydantic's JSON Schema."""

    annotation: str
    schema: dict[str, Any]


@dataclass(frozen=True)
class FieldTypes:
    """The types of one program's fields, with the definitions their schemas share."""

    definitions: dict[str, Any]
    fields: tuple[FieldType, ...]

    def self_contained(self, index: int) -> dict[str, Any]:
        """Field ``index``'s schema with the definitions it reaches under ``$defs``.

        A trace carries each field's schema on its own, so a schema that references
        a definition carries that definition with it. A reference resolves against
        the schema's own root, as it does in any JSON Schema document.
        """
        schema = self.fields[index].schema
        reached = _reachable(schema, self.definitions)
        if not reached:
            return dict(schema)
        return {**schema, "$defs": {name: self.definitions[name] for name in sorted(reached)}}


def describe(annotations: Iterable[Any]) -> FieldTypes:
    """The types of a program's fields, given their live annotations in order."""
    annotations = list(annotations)
    adapters = _adapters(annotations)
    schemas: dict[int, dict[str, Any]] = {}
    definitions: dict[str, Any] = {}
    if adapters:
        import pydantic

        try:
            generated, shared = pydantic.TypeAdapter.json_schemas(
                [(index, "validation", adapter) for index, adapter in adapters.items()],
                ref_template=_REF_TEMPLATE,
            )
            json.dumps([list(generated.values()), shared], allow_nan=False)
        except Exception:
            # Each type described itself alone, so a failure here is pydantic's.
            # The fields then accept any value rather than break a trace or a deploy.
            generated, shared = {}, {}
        schemas = {key: _with_property_order(schema) for (key, _mode), schema in generated.items()}
        definitions = {name: _with_property_order(schema) for name, schema in shared.get("$defs", {}).items()}
    return FieldTypes(
        definitions=definitions,
        fields=tuple(
            FieldType(annotation=annotation_name(annotation), schema=schemas.get(index, {}))
            for index, annotation in enumerate(annotations)
        ),
    )


@dataclass(frozen=True)
class SignatureTypes:
    """A DSPy signature's field types, inputs and outputs described together."""

    types: FieldTypes
    inputs: tuple[FieldType, ...]
    outputs: tuple[FieldType, ...]

    def self_contained_inputs(self) -> list[dict[str, Any]]:
        return [self.types.self_contained(index) for index in range(len(self.inputs))]

    def self_contained_outputs(self) -> list[dict[str, Any]]:
        offset = len(self.inputs)
        return [self.types.self_contained(offset + index) for index in range(len(self.outputs))]


_SIGNATURES: weakref.WeakKeyDictionary[Any, SignatureTypes] = weakref.WeakKeyDictionary()


def describe_signature(signature: Any) -> SignatureTypes:
    """The types of ``signature``'s input and output fields, in declaration order.

    A DSPy signature is a class, and its fields do not change once it is built, so
    the answer is kept for as long as the class lives. The callback asks once per
    module call.
    """
    try:
        return _SIGNATURES[signature]
    except (KeyError, TypeError):
        pass
    inputs = list(_field_annotations(getattr(signature, "input_fields", {})))
    outputs = list(_field_annotations(getattr(signature, "output_fields", {})))
    described = describe(inputs + outputs)
    result = SignatureTypes(
        types=described,
        inputs=described.fields[: len(inputs)],
        outputs=described.fields[len(inputs) :],
    )
    try:
        _SIGNATURES[signature] = result
    except TypeError:
        # Not weakly referenceable, so not kept.
        pass
    return result


def _field_annotations(fields: Mapping[str, Any]) -> Iterable[Any]:
    for field_info in fields.values():
        yield getattr(field_info, "annotation", typing.Any)


def _adapters(annotations: list[Any]) -> dict[int, Any]:
    """A pydantic ``TypeAdapter`` for each annotation pydantic can describe alone."""
    import pydantic

    adapters: dict[int, Any] = {}
    for index, annotation in enumerate(annotations):
        if isinstance(annotation, (str, typing.ForwardRef)):
            # An annotation kept as text that nothing resolved. pydantic would look
            # the name up in this module, which is not where the program defined it.
            continue
        try:
            adapter = pydantic.TypeAdapter(annotation)
            # A schema is JSON: a default of `inf` would make it something else.
            json.dumps(adapter.json_schema(ref_template=_REF_TEMPLATE), allow_nan=False)
        except Exception:
            continue
        adapters[index] = adapter
    return adapters


#: The keyword that states the order a class declares its fields in. A JSON object's
#: key order does not survive storage or every reader: Postgres ``jsonb`` reorders
#: keys, Go re-encodes a map's keys sorted, and a JavaScript object moves integer-like
#: keys first. So each schema with ``properties`` states the order as a list.
PROPERTY_ORDER = "x-property-order"

# The JSON Schema keywords whose value is a schema, a list of schemas, or a map from
# names to schemas. Every other keyword holds data, such as a default, and is left
# as written.
_SCHEMA_KEYWORDS = frozenset(
    ("items", "additionalProperties", "not", "if", "then", "else", "contains", "propertyNames")
    + ("unevaluatedItems", "unevaluatedProperties", "contentSchema")
)
_SCHEMA_LIST_KEYWORDS = frozenset(("anyOf", "oneOf", "allOf", "prefixItems"))
_SCHEMA_MAP_KEYWORDS = frozenset(("properties", "patternProperties", "$defs", "definitions", "dependentSchemas"))


def _with_property_order(schema: Any) -> Any:
    """``schema`` with :data:`PROPERTY_ORDER` on each object schema that has properties.

    The order is pydantic's, which is the order the class declares its fields in.
    """
    if not isinstance(schema, Mapping):
        return schema
    out: dict[str, Any] = {}
    for key, value in schema.items():
        if key in _SCHEMA_KEYWORDS:
            out[key] = _with_property_order(value)
        elif key in _SCHEMA_LIST_KEYWORDS and isinstance(value, list):
            out[key] = [_with_property_order(item) for item in value]
        elif key in _SCHEMA_MAP_KEYWORDS and isinstance(value, Mapping):
            out[key] = {name: _with_property_order(item) for name, item in value.items()}
        else:
            out[key] = value
    properties = schema.get("properties")
    if isinstance(properties, Mapping):
        out[PROPERTY_ORDER] = list(properties)
    return out


def references(schema: Any, path: str = "") -> Iterator[tuple[str, str]]:
    """Every reference ``schema`` makes, with the path to it, in document order.

    A reference is a ``$ref``, or a target of a tagged union's
    ``discriminator.mapping``, which pydantic writes as ``"#/$defs/<name>"``. The walk
    follows only keywords whose value is a schema, so a class's field named
    ``default`` is a schema under ``properties``, while a ``default`` keyword holds a
    value the user wrote and is never read as a reference.
    """
    if not isinstance(schema, Mapping):
        return
    for key, value in schema.items():
        here = f"{path}.{key}"
        if key == "$ref":
            if isinstance(value, str):
                yield here, value
        elif key == "discriminator" and isinstance(value, Mapping):
            mapping = value.get("mapping")
            if isinstance(mapping, Mapping):
                for label, target in mapping.items():
                    if isinstance(target, str):
                        yield f"{here}.mapping.{label}", target
        elif key in _SCHEMA_KEYWORDS or key in _SCHEMA_LIST_KEYWORDS:
            # `items` is a list of schemas in drafts before 2020-12.
            children = value if isinstance(value, list) else [value]
            for index, child in enumerate(children):
                yield from references(child, f"{here}[{index}]" if isinstance(value, list) else here)
        elif key in _SCHEMA_MAP_KEYWORDS and isinstance(value, Mapping):
            for name, child in value.items():
                yield from references(child, f"{here}.{name}")


def _reachable(schema: Any, definitions: Mapping[str, Any]) -> set[str]:
    reached: set[str] = set()
    pending = [schema]
    while pending:
        for _path, target in references(pending.pop()):
            if target.startswith(REF_PREFIX):
                name = target[len(REF_PREFIX) :]
                if name not in reached and name in definitions:
                    reached.add(name)
                    pending.append(definitions[name])
    return reached


def stated_description(name: str, field: Any) -> str | None:
    """The description the program states for the DSPy field ``name``, or None.

    DSPy gives a field declared without ``desc`` the placeholder ``${name}``
    (``SignatureMeta.__new__``), which states nothing about the field, so it reads
    as no description.
    """
    extra = getattr(field, "json_schema_extra", None) or {}
    desc = extra.get("desc")
    if not isinstance(desc, str) or not desc or desc == f"${{{name}}}":
        return None
    return desc


# A close port of DSPy's `get_annotation_name` and
# `_quoted_string_for_literal_type_annotation` (`dspy/adapters/utils.py`, read at
# dspy 3.5.0). DSPy 3.3.0 spells a PEP 604 union `UnionType[...]` where 3.4.1 and
# later spell it `Union[...]`, so the SDK keeps the later spelling for every DSPy
# it supports. Two additions: an annotation kept as text is its text, and a
# `ForwardRef` is its argument. See LINEAGE.md.
def annotation_name(annotation: Any) -> str:
    """How DSPy spells ``annotation`` in the prompt it builds."""
    if isinstance(annotation, str):
        return annotation
    if isinstance(annotation, typing.ForwardRef):
        return annotation.__forward_arg__
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if origin is types.UnionType:
        origin = typing.Union  # pyright: ignore[reportDeprecated]  # DSPy names the union this way
    if origin is None:
        if _is_reasoning(annotation):
            # DSPy names its reasoning field `str`, as ChainOfThought always has.
            return "str"
        name = getattr(annotation, "__name__", None)
        return name if isinstance(name, str) else str(annotation)
    if origin is typing.Literal:
        rendered = ", ".join(_quoted(arg) if isinstance(arg, str) else annotation_name(arg) for arg in args)
    else:
        rendered = ", ".join(annotation_name(arg) for arg in args)
    return f"{annotation_name(origin)}[{rendered}]"


def _quoted(text: str) -> str:
    has_single = "'" in text
    has_double = '"' in text
    if has_single and not has_double:
        return f'"{text}"'
    if has_single and has_double:
        escaped = text.replace("'", "\\'")
        return f"'{escaped}'"
    return f"'{text}'"


def _is_reasoning(annotation: Any) -> bool:
    if not isinstance(annotation, type) or annotation.__name__ != "Reasoning":
        return False
    try:
        from dspy.adapters.types.reasoning import Reasoning  # pyright: ignore[reportMissingTypeStubs]
    except ImportError:
        return False
    return annotation is Reasoning
