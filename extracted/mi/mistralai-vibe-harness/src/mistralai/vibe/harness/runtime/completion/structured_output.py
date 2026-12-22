"""Portable structured-output requests, mapped to each provider's native payload.

`CompletionConfig.response_format` is a raw provider-shaped dict on purpose (see `config.py`):
each provider speaks its own convention (OpenAI's top-level `response_format`, Anthropic's
`output_config.format`, Mistral's SDK kwarg). Hiding the field name is not enough on its own --
a caller still has to know the envelope shape (`json_schema` wrapping, strict-mode
`additionalProperties` and `required` rules) to build a payload that actually constrains the
model. This module is that missing piece: it turns one provider-neutral output type (a Turn's
`OutputType`, or a pydantic model) into the right payload for a given provider, so no caller of
the Session API needs its own copy of that mapping.

A custom provider takes the payload of its `adapter_capabilities.wire` when it sets
`adapter_capabilities.structured_output`. Without the flag it is sent no format for a Turn's output
type: the reply is parsed against the type as it comes back.

A model that cannot answer in the format fails the request with `OutputTypeUnsupportedError`:
before any model call when its catalogue says it takes no structured outputs, and after the one
call when its provider refuses the schema (Anthropic refuses a recursive one). The format is never
moved into the prompt instead.
"""

import json
from collections.abc import Callable, Mapping
from typing import Literal, cast

from pydantic import BaseModel, JsonValue

from ...core import protocol as core_protocol
from ...session_values import OutputType
from .models import (
    CompletionError,
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionFailure,
)


def response_format_output_type(
    response_format: Mapping[str, object] | None,
) -> Literal["json", "text"] | None:
    """Name the output format a request's response_format asks for, or None without one."""
    # Every built-in provider's response_format asks for JSON, except OpenAI's
    # explicit {"type": "text"}.
    if response_format is None:
        return None
    return "text" if response_format.get("type") == "text" else "json"


class UnsupportedStructuredOutputProviderError(ValueError):
    """The provider name is not a built-in provider, so no output type mapping exists for it."""

    def __init__(self, provider: str) -> None:
        self.provider = provider
        super().__init__(f"output_type has no mapping for provider {provider!r}")


type ResponseFormatMapper = Callable[[core_protocol.OutputType], dict[str, JsonValue]]
"""Maps a Turn's output type to the response_format payload of one Session's completion provider."""


class OutputTypeUnsupportedError(CompletionError):
    """The model takes no structured outputs, so a request cannot ask it for an output type."""

    def __init__(self, *, model: str, output_type: str | None) -> None:
        asked = "a response_format" if output_type is None else f"output type {output_type!r}"
        super().__init__(
            CompletionFailure(
                kind="output_type_unsupported",
                message=(
                    f"Model {model!r} takes no structured outputs, so a turn cannot ask it for "
                    f"{asked}. No model call was made."
                ),
                details={
                    "reason": "model_takes_no_structured_outputs",
                    "model": model,
                    "output_type": output_type,
                },
            )
        )


def agent_request_response_format(
    output_type: core_protocol.OutputType | None,
    *,
    config_response_format: dict[str, JsonValue] | None,
    mapper: ResponseFormatMapper | None,
    model: str,
    structured_outputs: bool | None = None,
) -> dict[str, JsonValue] | None:
    """Return the response_format of one agent completion request.

    A request of a Turn with an output type asks for that type; any other agent request asks
    for the completion config's own `response_format`. Without a mapper (a custom provider without
    `adapter_capabilities.structured_output`) a Turn's request asks for no format: its reply is
    still parsed against the output type.

    `structured_outputs` is what the model's catalogue says, None when it says nothing. A request
    that asks for a format raises `OutputTypeUnsupportedError` when it is False: the provider
    would refuse the format, so no model call is made.
    """

    if output_type is None:
        response_format = config_response_format
    elif mapper is None:
        return None
    else:
        response_format = mapper(output_type)
    if response_format is not None and structured_outputs is False:
        raise OutputTypeUnsupportedError(
            model=model,
            output_type=output_type.name
            if output_type is not None
            else response_format_name(response_format),
        )
    return response_format


def name_refused_output_type(
    outcome: CompletionExecutionResult,
    response_format: Mapping[str, object] | None,
    output_type: core_protocol.OutputType | None = None,
) -> CompletionExecutionResult:
    """Name the output type in a provider's refusal of a request's format.

    The provider's adapter sees only the payload: the host adds the type's name, so the error
    says which type the provider refused, and why. The name is the turn's `output_type`, else the
    one the payload carries (an Agent's own `output_type`). A request that asked for no format
    cannot have its format refused: its failure is a plain provider failure.
    """

    if not isinstance(outcome, CompletionExecutionFailed):
        return outcome
    failure = outcome.failure
    if failure.kind != "output_type_unsupported":
        return outcome
    if response_format is None:
        return CompletionExecutionFailed(failure=failure.model_copy(update={"kind": "provider"}))
    name = output_type.name if output_type is not None else response_format_name(response_format)
    refused = "the response_format" if name is None else f"output type {name!r}"
    details = (
        cast(dict[str, JsonValue], failure.details) if isinstance(failure.details, dict) else {}
    )
    return CompletionExecutionFailed(
        failure=failure.model_copy(
            update={
                "message": f"The model provider refused {refused}. {failure.message}",
                "details": {**details, "reason": "provider_refused_schema", "output_type": name},
            }
        )
    )


def response_format_name(response_format: Mapping[str, object]) -> str | None:
    """Return the output type name a provider payload carries, or None without one.

    Mistral, OpenAI and the Responses API payloads carry the name; an Anthropic or Ollama payload
    has only the schema, whose `title` pydantic sets to the model's name.
    """

    json_schema = response_format.get("json_schema")
    if isinstance(json_schema, Mapping):
        name = cast(Mapping[str, object], json_schema).get("name")
        if isinstance(name, str):
            return name
    name = response_format.get("name")
    if isinstance(name, str):
        return name
    schema = response_format.get("schema", response_format)
    title = cast(Mapping[str, object], schema).get("title") if isinstance(schema, Mapping) else None
    return title if isinstance(title, str) else None


def build_response_format_payload(
    output_type: core_protocol.OutputType, *, provider: str
) -> dict[str, JsonValue]:
    """Map a provider-neutral output type to one provider's native structured-output payload.

    The schema is a strict json_schema. Shapes strict mode cannot express (`dict`, `Any`, tuple
    and set fields, a non-object root) are sent unchanged; OpenAI-routed models reject them.
    Anthropic gets the schema without the keywords it does not take (number, string length and
    array size limits, `additionalProperties` other than false, other string formats), each written
    into its field's description instead, as Anthropic's own SDKs do; the reply is still validated
    against the full type. A schema the provider refuses, such as a recursive one on Anthropic,
    fails the request with the provider's own reason.

    The payload goes in the field each adapter forwards it to: Chat Completions'
    `response_format` (mistral, openai), Anthropic's `output_config.format`, Ollama's `format`,
    the Responses API's `text.format` and Gemini's `generationConfig`.
    """

    schema = cast(
        dict[str, JsonValue], _strict_root(cast(dict[str, object], output_type.json_schema))
    )
    match provider:
        case "mistral" | "openai":
            return {
                "type": "json_schema",
                "json_schema": {"name": output_type.name, "schema": schema, "strict": True},
            }
        case "openai_responses":
            return {
                "type": "json_schema",
                "name": output_type.name,
                "schema": schema,
                "strict": True,
            }
        case "anthropic":
            return {
                "type": "json_schema",
                "schema": cast(
                    dict[str, JsonValue], _anthropic_schema(cast(dict[str, object], schema))
                ),
            }
        case "ollama":
            return schema
        case "gemini":
            return {"responseMimeType": "application/json", "responseJsonSchema": schema}
        case _:
            raise UnsupportedStructuredOutputProviderError(provider)


def build_structured_output_response_format(
    model: type[BaseModel], *, provider: str
) -> dict[str, JsonValue]:
    """Map a response_format model to one provider's native structured-output payload."""

    output_type = OutputType.from_model(model)
    return build_response_format_payload(
        core_protocol.OutputType(name=output_type.name, json_schema=output_type.json_schema),
        provider=provider,
    )


def _strict_root(schema: dict[str, object]) -> dict[str, object]:
    """Return a copy of a JSON Schema that strict json_schema mode accepts."""

    # A recursive model's schema is a bare `$ref` to its own definition, but strict mode needs an
    # object at the root: inline that one definition there.
    ref = schema.get("$ref")
    definition = _resolve_local_ref(schema, ref) if isinstance(ref, str) else None
    if definition is not None:
        schema = {**definition, **{key: value for key, value in schema.items() if key != "$ref"}}
    return _strict_schema(schema)


_SUBSCHEMA_LIST_KEYWORDS = ("anyOf", "oneOf", "allOf", "prefixItems")


def _strict_schema(node: dict[str, object]) -> dict[str, object]:
    # Every property is required below, so `default` means nothing (and strict mode does not list
    # it). Only schema nodes reach here, so a property named `default` is kept.
    node = {key: value for key, value in node.items() if key != "default"}
    ref = node.get("$ref")
    if isinstance(ref, str) and len(node) > 1:
        # Strict mode rejects a `$ref` next to other keywords ("$ref cannot have keywords
        # {'description'}"), which pydantic emits for a described nested-model field. A one-branch
        # `anyOf` keeps the keywords without copying the definition, so the schema stays the size
        # of the model even when described fields nest.
        keywords = {key: value for key, value in node.items() if key != "$ref"}
        return {"anyOf": [{"$ref": ref}], **keywords}

    strict = dict(node)
    definitions = node.get("$defs")
    if isinstance(definitions, dict):
        strict["$defs"] = {
            name: _strict_subschema(definition)
            for name, definition in cast(dict[str, object], definitions).items()
        }
    properties = node.get("properties")
    if isinstance(properties, dict):
        property_schemas = cast(dict[str, object], properties)
        strict["properties"] = {
            name: _strict_subschema(property_schema)
            for name, property_schema in property_schemas.items()
        }
        # Strict mode requires every property: a defaulted field is then always written (a nullable
        # one as null), which still validates against the pydantic model.
        strict["required"] = list(property_schemas)
    if isinstance(properties, dict) and not isinstance(node.get("additionalProperties"), dict):
        # Also overrides `extra="allow"`'s `true`: a model that allows extra fields still accepts
        # an answer without any.
        strict["additionalProperties"] = False
    elif node.get("type") == "object":
        strict.setdefault("additionalProperties", False)
    items = node.get("items")
    if isinstance(items, dict):
        strict["items"] = _strict_subschema(items)
    for keyword in _SUBSCHEMA_LIST_KEYWORDS:
        variants = node.get(keyword)
        if isinstance(variants, list):
            strict[keyword] = [
                _strict_subschema(variant) for variant in cast(list[object], variants)
            ]
    # pydantic never emits `oneOf` next to `anyOf`; merging them would change the union.
    if "oneOf" in strict and "anyOf" not in strict:
        # Strict mode does not permit `oneOf`, which pydantic emits with a `discriminator` for a
        # discriminated union. Each variant's `const` tag still tells the variants apart.
        strict["anyOf"] = strict.pop("oneOf")
        strict.pop("discriminator", None)
    return strict


def _strict_subschema(node: object) -> object:
    if not isinstance(node, dict):
        return node
    return _strict_schema(cast(dict[str, object], node))


# From Anthropic's structured outputs docs: the keywords it rejects, and the formats it takes.
_ANTHROPIC_DROPPED_KEYWORDS = (
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "multipleOf",
    "minLength",
    "maxLength",
    "maxItems",
    "uniqueItems",
    "minProperties",
    "maxProperties",
)
_ANTHROPIC_FORMATS = frozenset(
    {"date-time", "time", "date", "duration", "email", "hostname", "uri", "ipv4", "ipv6", "uuid"}
)


def _anthropic_schema(node: dict[str, object]) -> dict[str, object]:
    """Return a copy of a strict schema without the keywords Anthropic rejects.

    Each dropped keyword is written into the node's description, so the model still sees it.
    """

    kept = dict(node)
    moved: dict[str, object] = {
        key: kept.pop(key) for key in _ANTHROPIC_DROPPED_KEYWORDS if key in kept
    }
    min_items = kept.get("minItems")
    if isinstance(min_items, int) and min_items > 1:
        moved["minItems"] = kept.pop("minItems")
    string_format = kept.get("format")
    if isinstance(string_format, str) and string_format not in _ANTHROPIC_FORMATS:
        moved["format"] = kept.pop("format")
    extra = kept.get("additionalProperties")
    if extra is not None and extra is not False:
        # A `dict` field's value schema: Anthropic takes only false, so the field asks for an
        # empty object, as Anthropic's own SDKs send it.
        moved["additionalProperties"] = extra
        kept["additionalProperties"] = False
    for keyword in ("properties", "$defs"):
        children = kept.get(keyword)
        if isinstance(children, dict):
            kept[keyword] = {
                name: _anthropic_subschema(child)
                for name, child in cast(dict[str, object], children).items()
            }
    items = kept.get("items")
    if isinstance(items, dict):
        kept["items"] = _anthropic_subschema(items)
    for keyword in _SUBSCHEMA_LIST_KEYWORDS:
        variants = kept.get(keyword)
        if isinstance(variants, list):
            kept[keyword] = [
                _anthropic_subschema(variant) for variant in cast(list[object], variants)
            ]
    if moved:
        constraints = ", ".join(f"{key}: {json.dumps(value)}" for key, value in moved.items())
        description = kept.get("description")
        prefix = f"{description}\n\n" if isinstance(description, str) and description else ""
        kept["description"] = f"{prefix}{{{constraints}}}"
    return kept


def _anthropic_subschema(node: object) -> object:
    if not isinstance(node, dict):
        return node
    return _anthropic_schema(cast(dict[str, object], node))


def _resolve_local_ref(root: dict[str, object], ref: str) -> dict[str, object] | None:
    if not ref.startswith("#/"):
        return None
    resolved: object = root
    for segment in ref.removeprefix("#/").split("/"):
        if not isinstance(resolved, dict):
            return None
        resolved = cast(dict[str, object], resolved).get(segment)
    if not isinstance(resolved, dict):
        return None
    return cast(dict[str, object], resolved)


__all__ = [
    "OutputTypeUnsupportedError",
    "ResponseFormatMapper",
    "UnsupportedStructuredOutputProviderError",
    "agent_request_response_format",
    "build_response_format_payload",
    "build_structured_output_response_format",
    "name_refused_output_type",
    "response_format_name",
    "response_format_output_type",
]
