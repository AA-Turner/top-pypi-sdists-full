"""Machine-readable contract for the Python decorators Mantle authors write.

:func:`build_decorator_contract` describes ``@tool`` and every public hook
decorator as JSON-serialisable data, so Studio can read decorator names,
parameters, and injection rules without parsing Python. The contract is read
from the decorators themselves,
:data:`~rasa.mantle.hooks.points.HOOK_POINT_SPECS`, and the tool schema
builder, so it changes when they do. It is not JSON Schema for a YAML file.
"""

from __future__ import annotations

import dataclasses
import inspect
import types
import typing
from typing import Any, Callable, Optional

from rasa.mantle.hooks.constants import (
    FAIL_OPEN,
    HOOK_LANE_ATTR,
    HOOK_POINT_ATTR,
    HOOK_TIMEOUT_MS_ATTR,
)
from rasa.mantle.hooks.decorators import public_decorators_by_name
from rasa.mantle.hooks.points import HOOK_POINT_SPECS, HookPointSpec
from rasa.mantle.hooks.types import MODIFY_LANE, OBSERVE_LANE, ControlSignal
from rasa.mantle.llm.tool_parameter_constraints import CONSTRAINT_KEYWORDS
from rasa.mantle.llm.tool_parameter_descriptions import STRUCTURED_ANNOTATION_RULES
from rasa.mantle.llm.tool_parameter_resolution import (
    FORMATTED_STRING_TYPES,
    PYTHON_TYPE_TO_JSON_TYPE,
)
from rasa.mantle.llm.tool_parameter_schema import (
    annotation_to_json_schema,
    unschemable_annotation_reason,
)
from rasa.mantle.tools.constants import (
    SCHEMA_EXCLUDED_TOOL_PARAMETERS,
    TOOL_CONTEXT_PARAMETER,
)
from rasa.mantle.tools.decorator import ToolContext, tool
from rasa.mantle.tools.result import ToolResult

DECORATOR_CONTRACT_KIND = "python_decorator_contract"
HOOKS_IMPORT_PATH = "rasa.mantle.hooks"

CONTRACT_VERSION = 1

_CONTRACT_DESCRIPTION = (
    "Python decorators Mantle authors write in tool and hook modules. "
    "This is a contract document, not JSON Schema for a YAML file."
)

_PARAMETER_ENTRY = "One argument of a decorator or a control-signal constructor."
_PARAMETER_NAME = "Argument name as the author writes it."
_PARAMETER_TYPE = (
    "Annotation as text, such as str, int | None, Optional[str], or list[str]."
)
_PARAMETER_KEYWORD_ONLY = "True when the argument cannot be passed positionally."
_PARAMETER_REQUIRED = "True when the author must pass the argument."
_PARAMETER_DEFAULT = (
    "Present only when required is false. The value used when the author "
    "omits the argument. null means the default is None."
)

FIELD_GLOSSARY: dict[str, str] = {
    "contract_version": (
        "Shape version of this document. Starts at 1. Bump it when a key is "
        "removed, renamed, or changes meaning, so a reader of the previous "
        "shape would break. Adding a decorator, a payload field, or a "
        "control signal does not bump it. This is not the Rasa release."
    ),
    "kind": (
        "Fixed marker python_decorator_contract. A reader that globs every "
        "JSON file in this directory uses it to skip this file when it "
        "expects a YAML JSON Schema."
    ),
    "description": "What this file is, in one sentence.",
    "field_glossary": (
        "Meaning of each field path in this document. A path uses [] for "
        "each element of an array and * for a map whose keys are catalogue "
        "names rather than fields."
    ),
    "tool": (
        "Contract for the @tool decorator authors apply to async functions "
        "in tools.py and tools/."
    ),
    "tool.decorator": "Decorator name, without @.",
    "tool.import_from": "Module the author imports the decorator from.",
    "tool.call_required": (
        "True when the author must call the decorator. "
        '@tool(description="...") is valid. A bare @tool is not, because '
        "description is a required keyword argument."
    ),
    "tool.decorator_parameters": "Arguments of @tool itself, not of the tool function.",
    "tool.decorator_parameters[]": _PARAMETER_ENTRY,
    "tool.decorator_parameters[].name": _PARAMETER_NAME,
    "tool.decorator_parameters[].type": _PARAMETER_TYPE,
    "tool.decorator_parameters[].keyword_only": _PARAMETER_KEYWORD_ONLY,
    "tool.decorator_parameters[].required": _PARAMETER_REQUIRED,
    "tool.decorator_parameters[].default": _PARAMETER_DEFAULT,
    "tool.function": "Rules for the function @tool decorates.",
    "tool.function.async": "True when the function must be declared with async def.",
    "tool.function.returns": "Type the function must return.",
    "tool.function.returns.name": "Class name of the return type.",
    "tool.function.returns.import_from": (
        "Module the author imports the return type from."
    ),
    "tool.injected_parameters": (
        "Parameters the runtime passes into the tool function. They are "
        "not part of the schema the LLM sees."
    ),
    "tool.injected_parameters[]": "One runtime-injected parameter.",
    "tool.injected_parameters[].name": (
        "Parameter name the author declares and the runtime passes as a keyword."
    ),
    "tool.injected_parameters[].type": "Type of the injected parameter.",
    "tool.injected_parameters[].type.name": "Class name of the injected parameter.",
    "tool.injected_parameters[].type.import_from": (
        "Module the author imports the injected type from."
    ),
    "tool.injected_parameters[].passed_as": (
        "How the runtime supplies the value. keyword means it is passed by name."
    ),
    "tool.injected_parameters[].in_tool_schema": (
        "False when this parameter is left out of the schema sent to the LLM."
    ),
    "tool.tool_schema": (
        "How the runtime turns the rest of the function signature into the "
        "schema the LLM sees."
    ),
    "tool.tool_schema.name_source": "Where the tool name in that schema comes from.",
    "tool.tool_schema.description_source": (
        "Where the tool description in that schema comes from."
    ),
    "tool.schema_excluded_parameters": (
        "Parameter names left out of the LLM schema that the runtime does "
        "not inject. Injected names are listed under injected_parameters."
    ),
    "tool.schema_excluded_parameters[]": (
        "One parameter name the schema builder skips without passing a value."
    ),
    "tool.schema_excluded_parameters[].name": (
        "Parameter name as the author would declare it."
    ),
    "tool.schema_excluded_parameters[].injected": (
        "False. The runtime does not pass this parameter."
    ),
    "tool.schema_excluded_parameters[].in_tool_schema": (
        "False. The name does not appear in the schema sent to the LLM."
    ),
    "tool.tool_schema.parameters_source": (
        "Which function parameters become properties of that schema: every "
        "parameter that is neither injected nor listed in "
        "schema_excluded_parameters."
    ),
    "tool.tool_schema.required_rule": (
        "Which of those properties are required: parameters declared without "
        "a default."
    ),
    "tool.tool_schema.additional_properties": (
        "False when the generated object schema rejects unknown properties."
    ),
    "tool.tool_schema.optional_annotations": (
        "How Optional[T] and T | None are mapped on a parameter with a "
        "default: the schema uses T, so the parameter can be left out. Where "
        "a value cannot be left out, see nullable_annotations."
    ),
    "tool.tool_schema.nullable_annotations": (
        "Places where Optional[T] and T | None also accept null, because the "
        "value cannot be left out."
    ),
    "tool.tool_schema.nullable_annotations[]": (
        "One place that accepts null and the schema it emits."
    ),
    "tool.tool_schema.nullable_annotations[].applies_to": (
        "Where the annotation appears: parameter_without_default or list_item."
    ),
    "tool.tool_schema.nullable_annotations[].annotation": (
        "Python annotation text, such as Optional[int]."
    ),
    "tool.tool_schema.nullable_annotations[].json_schema": (
        "JSON Schema the runtime emits at that place. Keys inside it are "
        "JSON Schema, not fields of this contract."
    ),
    "tool.tool_schema.constraint_keywords": (
        "JSON Schema keywords the runtime copies from the constraints in "
        "Annotated metadata, such as Field(ge=0) giving minimum."
    ),
    "tool.tool_schema.constraint_keywords[]": "One such keyword.",
    "tool.tool_schema.structured_annotations": (
        "Annotation kinds beyond type_mapping that the runtime maps to a "
        "JSON Schema. They may be nested inside list[...] and dict[str, T]. "
        "A union tagged by a discriminator is described with anyOf."
    ),
    "tool.tool_schema.structured_annotations[]": (
        "One kind of structured annotation and the rule for its schema."
    ),
    "tool.tool_schema.structured_annotations[].annotation": (
        "Annotation kind, such as Literal[...] or Pydantic model."
    ),
    "tool.tool_schema.structured_annotations[].json_schema_rule": (
        "How the JSON Schema for that kind is built."
    ),
    "tool.tool_schema.type_mapping": (
        "Python annotations the runtime maps to a JSON Schema, and the "
        "schema it emits for each."
    ),
    "tool.tool_schema.type_mapping[]": "One annotation and its JSON Schema.",
    "tool.tool_schema.type_mapping[].annotation": (
        "Python annotation text, such as str or list[int]."
    ),
    "tool.tool_schema.type_mapping[].json_schema": (
        "JSON Schema the runtime emits for that annotation. Keys inside it "
        "are JSON Schema, not fields of this contract."
    ),
    "tool.tool_schema.list_annotations": (
        "How every list[...] annotation is mapped. The value is an array. "
        "An item type in type_mapping uses that mapping. An item type that "
        "is not, and is not in structured_annotations, uses "
        "unmapped_item_json_schema. A bare list has no items schema and is "
        "listed in type_mapping."
    ),
    "tool.tool_schema.list_annotations.json_schema_type": (
        "JSON Schema type of every list annotation. array."
    ),
    "tool.tool_schema.list_annotations.unmapped_item_json_schema": (
        "JSON Schema of a list item whose type is not in type_mapping. "
        "Keys inside it are JSON Schema, not fields of this contract."
    ),
    "tool.tool_schema.unmapped_annotation_json_schema": (
        "JSON Schema used for an unannotated parameter or one annotated Any. "
        "Every other annotation outside type_mapping and "
        "structured_annotations is rejected, see unsupported_annotations."
    ),
    "tool.tool_schema.unsupported_annotations": (
        "Annotations that have no JSON Schema, and where they are rejected."
    ),
    "tool.tool_schema.unsupported_annotations.rejected_at": (
        "The points that fail on such an annotation: rasa train. A model "
        "trained earlier still loads, logs a warning, and the parameter "
        "receives the text the model sends until the model is retrained."
    ),
    "tool.tool_schema.unsupported_annotations.rejected_at[]": (
        "One point that rejects such an annotation."
    ),
    "tool.tool_schema.unsupported_annotations.examples": (
        "Annotations that are rejected, with the reason for each. Not exhaustive."
    ),
    "tool.tool_schema.unsupported_annotations.examples[]": (
        "One rejected annotation and why."
    ),
    "tool.tool_schema.unsupported_annotations.examples[].annotation": (
        "Python annotation text, such as Callable[..., Any]."
    ),
    "tool.tool_schema.unsupported_annotations.examples[].reason": (
        "Why the annotation has no JSON Schema."
    ),
    "hooks": "Contract for the public on_* and modify_* hook decorators.",
    "hooks.import_from": (
        "Module the author imports hook decorators, payloads, and control "
        "signals from."
    ),
    "hooks.call_required": (
        "True when the author must call the decorator, including when every "
        "argument is omitted. @on_turn_started() is valid. A bare "
        "@on_turn_started is not, because the decorator is a factory."
    ),
    "hooks.function": "Rules for the function a hook decorator registers.",
    "hooks.function.async": "True when the function must be declared with async def.",
    "hooks.function.payload_parameter_count": (
        "How many parameters the function takes. Each hook takes one, the payload."
    ),
    "hooks.lanes": "Rules shared by every decorator of a lane.",
    "hooks.lanes.observe": "Rules for on_* decorators.",
    "hooks.lanes.observe.returns": "What an observe hook returns. None means no value.",
    "hooks.lanes.observe.max_per_point": (
        "How many observe hooks one point may have. null means many."
    ),
    "hooks.lanes.observe.awaited": (
        "False when the engine does not wait for these hooks on the turn path."
    ),
    "hooks.lanes.observe.fail_policy": (
        "What an observe hook does on crash or timeout. open means the "
        "error is logged and the turn continues. Every observe point uses "
        "this policy."
    ),
    "hooks.lanes.modify": "Rules for modify_* decorators.",
    "hooks.lanes.modify.returns": (
        "What a modify hook returns. payload_type means the same payload "
        "class the decorator's payload_type names."
    ),
    "hooks.lanes.modify.max_per_point": (
        "How many modify hooks one point may have. A second registration "
        "fails at train time."
    ),
    "hooks.lanes.modify.awaited": (
        "True when the engine waits for the modify hook before continuing."
    ),
    "hooks.decorators": "One entry per public hook decorator, in catalogue order.",
    "hooks.decorators[]": "One public hook decorator.",
    "hooks.decorators[].name": "Decorator name, without @.",
    "hooks.decorators[].point": "Insertion point this decorator registers.",
    "hooks.decorators[].lane": "observe for on_*, modify for modify_*.",
    "hooks.decorators[].parameters": "Arguments of the decorator itself.",
    "hooks.decorators[].parameters[]": _PARAMETER_ENTRY,
    "hooks.decorators[].parameters[].name": _PARAMETER_NAME,
    "hooks.decorators[].parameters[].type": _PARAMETER_TYPE,
    "hooks.decorators[].parameters[].keyword_only": _PARAMETER_KEYWORD_ONLY,
    "hooks.decorators[].parameters[].required": _PARAMETER_REQUIRED,
    "hooks.decorators[].parameters[].default": _PARAMETER_DEFAULT,
    "hooks.decorators[].default_timeout_ms": (
        "Timeout in milliseconds when the author omits timeout_ms."
    ),
    "hooks.decorators[].payload_type": (
        "Payload class the function's parameter must use. The class's JSON "
        "Schema is hooks.payloads under this name."
    ),
    "hooks.decorators[].fail_policy": (
        "open or closed. open logs a crash or timeout and keeps the "
        "original payload. closed stops the action. Observe entries are "
        "always open. Modify entries use the point's own policy."
    ),
    "hooks.decorators[].control_signals": (
        "Names of exceptions this point allows a modify hook to raise "
        "instead of returning a payload. Empty for every observe decorator. "
        "Constructors are under hooks.control_signals."
    ),
    "hooks.decorators[].control_signals[]": (
        "One control-signal name allowed at this decorator's point."
    ),
    "hooks.payloads": (
        "JSON Schema of each hook payload, keyed by the class name in "
        "decorators[].payload_type. Keys inside each schema are JSON Schema, "
        "not fields of this contract."
    ),
    "hooks.control_signals": (
        "Exceptions a modify hook may raise instead of returning a payload, "
        "keyed by class name. A decorator lists the names its point allows."
    ),
    "hooks.control_signals.*": "Constructor of one control signal.",
    "hooks.control_signals.*.import_from": (
        "Module the author imports this control signal from."
    ),
    "hooks.control_signals.*.parameters": "Constructor arguments.",
    "hooks.control_signals.*.parameters[]": _PARAMETER_ENTRY,
    "hooks.control_signals.*.parameters[].name": _PARAMETER_NAME,
    "hooks.control_signals.*.parameters[].type": _PARAMETER_TYPE,
    "hooks.control_signals.*.parameters[].keyword_only": _PARAMETER_KEYWORD_ONLY,
    "hooks.control_signals.*.parameters[].required": _PARAMETER_REQUIRED,
    "hooks.control_signals.*.parameters[].default": _PARAMETER_DEFAULT,
}


def build_decorator_contract() -> dict[str, Any]:
    """Returns the decorator contract for ``@tool`` and the public hooks.

    Returns:
        A JSON-serialisable mapping. ``contract_version`` is the document
        shape. ``field_glossary`` defines every field path. ``tool`` is the
        ``@tool`` contract and ``hooks`` is the hook decorator catalogue.
    """
    return {
        "contract_version": CONTRACT_VERSION,
        "kind": DECORATOR_CONTRACT_KIND,
        "description": _CONTRACT_DESCRIPTION,
        "field_glossary": FIELD_GLOSSARY,
        "tool": _tool_contract(),
        "hooks": _hooks_contract(),
    }


def _tool_contract() -> dict[str, Any]:
    return {
        "decorator": tool.__name__,
        "import_from": tool.__module__,
        # tool() is a factory, so authors must call it. The invoker awaits
        # the function, so it must be async. See rasa.mantle.tools.decorator.tool
        # and ToolInvoker._invoke_registered_tool.
        "call_required": True,
        "decorator_parameters": _callable_parameters(tool),
        "function": {"async": True, "returns": _type_reference(ToolResult)},
        "injected_parameters": [
            {
                "name": TOOL_CONTEXT_PARAMETER,
                "type": _type_reference(ToolContext),
                "passed_as": "keyword",
                "in_tool_schema": False,
            }
        ],
        "schema_excluded_parameters": [
            {"name": name, "injected": False, "in_tool_schema": False}
            for name in sorted(
                SCHEMA_EXCLUDED_TOOL_PARAMETERS - {TOOL_CONTEXT_PARAMETER}
            )
        ],
        "tool_schema": {
            "name_source": "function_name",
            "description_source": "decorator_parameter:description",
            "parameters_source": "function_parameters_except_schema_excluded",
            "required_rule": "parameters_without_default",
            "additional_properties": False,
            "optional_annotations": "unwrapped_to_inner_type",
            "type_mapping": _tool_type_mapping(),
            "list_annotations": _list_annotation_rule(),
            "nullable_annotations": _nullable_annotation_rules(),
            "constraint_keywords": sorted(CONSTRAINT_KEYWORDS),
            "structured_annotations": [
                dataclasses.asdict(rule) for rule in STRUCTURED_ANNOTATION_RULES
            ],
            "unmapped_annotation_json_schema": annotation_to_json_schema(object),
            "unsupported_annotations": _unsupported_annotation_rules(),
        },
    }


_UNSUPPORTED_ANNOTATION_EXAMPLES: tuple[Any, ...] = (
    typing.Callable[..., Any],
    dict[int, str],
    tuple,
)


def _nullable_annotation_rules() -> list[dict[str, Any]]:
    """Returns where ``Optional[T]`` accepts null, from the schema builder."""
    annotation = Optional[int]
    return [
        {
            "applies_to": "parameter_without_default",
            "annotation": _type_name(annotation),
            "json_schema": annotation_to_json_schema(annotation, allow_null=True),
        },
        {
            "applies_to": "list_item",
            "annotation": _type_name(annotation),
            "json_schema": annotation_to_json_schema(list[annotation])["items"],
        },
    ]


def _unsupported_annotation_rules() -> dict[str, Any]:
    return {
        "rejected_at": ["rasa train"],
        "examples": [
            {
                "annotation": _type_name(annotation),
                "reason": unschemable_annotation_reason(annotation),
            }
            for annotation in _UNSUPPORTED_ANNOTATION_EXAMPLES
        ],
    }


def _list_annotation_rule() -> dict[str, Any]:
    """Returns the published rule for ``list[T]`` from the schema builder.

    ``list[object]`` is the stand-in for an item type the mapping does not
    know. The builder still emits an array; only the item type falls back.
    """
    unmapped_list = annotation_to_json_schema(list[object])
    return {
        "json_schema_type": unmapped_list["type"],
        "unmapped_item_json_schema": unmapped_list["items"],
    }


def _tool_type_mapping() -> list[dict[str, Any]]:
    annotations: list[Any] = []
    for python_type in PYTHON_TYPE_TO_JSON_TYPE:
        annotations.append(python_type)
        annotations.append(types.GenericAlias(list, (python_type,)))
    annotations.extend(FORMATTED_STRING_TYPES)
    annotations.extend([list, dict])
    return [
        {
            "annotation": _type_name(annotation),
            "json_schema": annotation_to_json_schema(annotation),
        }
        for annotation in annotations
    ]


def _hooks_contract() -> dict[str, Any]:
    # These are not fields of HOOK_POINT_SPECS. Keep them aligned with
    # validation._validate_signature (async, one payload, observe returns
    # None, modify returns the payload), HookRegistry.register (many
    # observers, one modifier), runner.run_observers (not awaited on the
    # turn), and runner.run_modify (awaited). call_required matches
    # decorators._make_decorator, which returns a factory.
    return {
        "import_from": HOOKS_IMPORT_PATH,
        "call_required": True,
        "function": {"async": True, "payload_parameter_count": 1},
        "lanes": {
            OBSERVE_LANE: {
                "returns": "None",
                "max_per_point": None,
                "awaited": False,
                "fail_policy": FAIL_OPEN,
            },
            MODIFY_LANE: {
                "returns": "payload_type",
                "max_per_point": 1,
                "awaited": True,
            },
        },
        "decorators": [
            _hook_decorator_entry(name, decorator_factory)
            for name, decorator_factory in public_decorators_by_name.items()
        ],
        "payloads": {
            spec.payload_type.__name__: spec.payload_type.model_json_schema(
                by_alias=True
            )
            for spec in HOOK_POINT_SPECS.values()
        },
        "control_signals": {
            signal.__name__: {
                "import_from": HOOKS_IMPORT_PATH,
                "parameters": _callable_parameters(signal.__init__),
            }
            for signal in _all_control_signals()
        },
    }


def _hook_decorator_entry(
    name: str, decorator_factory: Callable[[], Callable[[Any], Any]]
) -> dict[str, Any]:
    registered = _register_probe(decorator_factory)
    point = getattr(registered, HOOK_POINT_ATTR)
    lane = getattr(registered, HOOK_LANE_ATTR)
    spec = HOOK_POINT_SPECS[point]
    is_modify = lane == MODIFY_LANE
    return {
        "name": name,
        "point": point,
        "lane": lane,
        "parameters": _callable_parameters(decorator_factory),
        "default_timeout_ms": getattr(registered, HOOK_TIMEOUT_MS_ATTR),
        "payload_type": spec.payload_type.__name__,
        "fail_policy": spec.fail_policy_modify if is_modify else FAIL_OPEN,
        "control_signals": _control_signal_names(spec) if is_modify else [],
    }


def _register_probe(decorator_factory: Callable[[], Callable[[Any], Any]]) -> Any:
    """Apply a hook decorator with defaults and return the decorated function.

    Hook decorators only attach point, lane, and timeout attributes, so the
    probe shows exactly what an author's hook would be registered with.
    """

    async def probe(payload: Any) -> None:
        return None

    return decorator_factory()(probe)


def _control_signal_names(spec: HookPointSpec) -> list[str]:
    return sorted(signal.__name__ for signal in spec.allowed_control_signals)


def _all_control_signals() -> list[ControlSignal]:
    signals: set[ControlSignal] = set()
    for spec in HOOK_POINT_SPECS.values():
        signals.update(spec.allowed_control_signals)
    return sorted(signals, key=lambda signal: signal.__name__)


def _callable_parameters(func: Callable[..., Any]) -> list[dict[str, Any]]:
    """Describe the parameters of *func*, excluding ``self``.

    Defaults are included only for optional parameters and must be
    JSON-serialisable.
    """
    hints = typing.get_type_hints(func)
    parameters: list[dict[str, Any]] = []
    for parameter in inspect.signature(func).parameters.values():
        if parameter.name == "self":
            continue
        required = parameter.default is inspect.Parameter.empty
        entry: dict[str, Any] = {
            "name": parameter.name,
            "type": _type_name(hints[parameter.name]),
            "keyword_only": parameter.kind is inspect.Parameter.KEYWORD_ONLY,
            "required": required,
        }
        if not required:
            entry["default"] = parameter.default
        parameters.append(entry)
    return parameters


def _type_reference(cls: type) -> dict[str, str]:
    return {"name": cls.__name__, "import_from": cls.__module__}


def _type_name(annotation: Any) -> str:
    if annotation is type(None):
        return "None"
    if isinstance(annotation, types.GenericAlias):
        return str(annotation)
    if isinstance(annotation, type):
        return annotation.__name__
    return str(annotation).replace("typing.", "")
