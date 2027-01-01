"""Convert validated tool arguments to the types a tool's signature declares.

The JSON schema sent to the LLM only describes the shape of the arguments. The
tool still receives the objects its annotations name, so enum members, models
and dataclasses arrive as instances and ``float`` parameters accept integers.
"""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Mapping
from typing import Any

import structlog
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PydanticUserError,
    TypeAdapter,
    ValidationError,
    create_model,
)

from rasa.mantle.constants import TOOL_TYPE_CACHE_SIZE
from rasa.mantle.llm.tool_parameter_resolution import resolve_parameter_annotations
from rasa.mantle.llm.tool_parameter_schema import unschemable_annotation_reason
from rasa.mantle.tools.constants import SCHEMA_EXCLUDED_TOOL_PARAMETERS

structlogger = structlog.get_logger(__name__)


class ArgumentConversionError(ValueError):
    """Arguments that do not satisfy the tool function's declared types."""

    def __init__(self, message: str, fields: tuple[str, ...]) -> None:
        """Keep the dotted field paths so logs can name them without values."""
        super().__init__(message)
        self.fields = fields


def convert_tool_arguments(
    func: Callable[..., Any],
    tool_args: Mapping[str, Any],
) -> dict[str, Any]:
    """Return ``tool_args`` coerced to the annotations of ``func``'s parameters.

    Only arguments the caller supplied are returned as converted values, so a
    parameter left out keeps its default in the function signature. Keys that
    are not parameters are passed through untouched.

    Raises:
        ArgumentConversionError: If a value does not fit its annotation.
    """
    arguments = dict(tool_args)
    try:
        model, field_names = _arguments_model(func)
        if model is None:
            return arguments
        # The arguments are JSON the schema check already accepted. A strict
        # model or field would refuse the JSON form of an enum or a date in
        # Python mode, which would make a valid call impossible.
        validated = model.model_validate(arguments, strict=False)
    except ValidationError as exc:
        raise _conversion_error(exc) from None
    except PydanticUserError as exc:
        # A type that is not fully defined cannot convert anything. Refusing the
        # call keeps the turn alive and the tool from running on raw JSON.
        structlogger.error(
            "mantle.tools.argument_types_unresolved",
            tool=func.__name__,
            error_type=type(exc).__name__,
        )
        raise ArgumentConversionError(
            f"The argument types of tool '{func.__name__}' are not resolved.",
            fields=(),
        ) from None
    for field_name, parameter_name in field_names.items():
        if field_name in validated.model_fields_set:
            arguments[parameter_name] = getattr(validated, field_name)
    return arguments


def prepare_argument_conversion(func: Callable[..., Any]) -> None:
    """Resolve the argument types of ``func`` now, while its module is registered.

    Pydantic finishes a model or dataclass that uses string annotations through
    its module, and the module can be dropped from ``sys.modules`` while a
    conversation still uses the model. A type finished here no longer needs it.
    """
    _arguments_model(func)


@functools.lru_cache(maxsize=TOOL_TYPE_CACHE_SIZE)
def _arguments_model(
    func: Callable[..., Any],
) -> tuple[type[BaseModel] | None, dict[str, str]]:
    """Build the model for ``func`` once; field names are positional and safe.

    Parameter names are used as aliases rather than field names because Python
    parameters may start with an underscore, which Pydantic reserves.
    """
    hints = resolve_parameter_annotations(func).resolved
    fields: dict[str, Any] = {}
    field_names: dict[str, str] = {}
    for parameter in inspect.signature(func).parameters.values():
        if parameter.name in SCHEMA_EXCLUDED_TOOL_PARAMETERS:
            continue
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue
        field_name = f"arg{len(field_names)}"
        annotation = _convertible(hints.get(parameter.name, Any))
        if parameter.default is parameter.empty:
            field = Field(alias=parameter.name)
        else:
            field = Field(default=parameter.default, alias=parameter.name)
        fields[field_name] = (annotation, field)
        field_names[field_name] = parameter.name
    if not fields:
        return None, {}
    model = create_model(
        f"{func.__name__}_arguments",
        __config__=ConfigDict(extra="ignore"),
        **fields,
    )
    return model, field_names


def _convertible(annotation: Any) -> Any:
    """Return ``annotation`` if Pydantic can convert to it, else ``Any``.

    An annotation with no JSON schema keeps the text the LLM sent, which is the
    schema the LLM was given for it. Pydantic would accept only values of the
    annotated type, such as a callable, and refuse that text.
    """
    if isinstance(annotation, str) or unschemable_annotation_reason(annotation):
        return Any
    try:
        TypeAdapter(annotation)
    except (PydanticUserError, TypeError):
        return Any
    return annotation


def _conversion_error(exc: ValidationError) -> ArgumentConversionError:
    problems: list[str] = []
    fields: list[str] = []
    for error in exc.errors(
        include_url=False,
        include_input=False,
        include_context=False,
    ):
        path = ".".join(str(part) for part in error["loc"])
        fields.append(path)
        problems.append(f"'{path}': {error['msg']}")
    return ArgumentConversionError(
        "Invalid tool arguments: " + "; ".join(problems),
        fields=tuple(fields),
    )
