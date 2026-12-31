"""Registry for custom (non-built-in) Completion Provider configurations.

Built-in providers (Mistral, OpenAI, OpenAI Responses, Anthropic, Ollama) are the
closed union in `config.py`. Anything else subclasses `CompletionConfigBase`, and
declaring a `type` discriminator on that subclass is what registers it: defining
the class registers it in the process that executes the `class` statement.

Registration is therefore process-local, and importing the owning module is the
whole contract. Every process that parses or builds a `CompletionConfig` payload
naming that type — including a Workflow worker — must import that module first;
an unrecognized `type` is refused rather than silently validated down to the base.
"""

import inspect
from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, ClassVar, get_args

from pydantic import AliasChoices, AliasPath, BaseModel, JsonValue, PrivateAttr, TypeAdapter

from .. import completion
from .model_facts import ModelFactSettings
from .profile import TEXT_AND_IMAGE, AdapterCapabilities, WireFormat
from .provider import CompletionProvider

# Discriminators owned by the closed built-in union, which an extension must not shadow.
# `config.py` derives the set from its canonical class tuple and reserves it here while
# being imported; `_register_completion_extension` imports `config` on first registration
# if it has not been imported yet.
_RESERVED_TYPES: frozenset[str] = frozenset()


def _reserve_builtin_completion_types(type_values: frozenset[str]) -> None:
    """Declare the discriminators the built-in union owns."""

    global _RESERVED_TYPES
    _RESERVED_TYPES = type_values


class CompletionConfigBase(ModelFactSettings, ABC):
    """A self-registering, non-built-in Completion Provider configuration.

    A subclass declares `type: Literal["..."]` — its discriminator on the wire —
    and implements `build_provider()`, which owns its own transport and
    credentials. `build_completion_provider()` calls it directly and never
    applies Mistral gateway fields to it.

    Declaring `type` is the registration: the `class` statement puts the subclass
    in this process's registry. A subclass that declares no `type` is an
    intermediate base and stays out of it, so shared behavior can be factored
    into a class that claims no wire identity of its own.

    `type` is deliberately left to the subclass rather than declared here as
    `str`: a type checker treats a mutable field as invariant, so narrowing an
    inherited `str` to a `Literal` is an incompatible override. Registration
    checks the discriminator instead.

    Every field of a subclass enters the serialized payload that crosses process
    and Workflow boundaries, so store credential references (an environment
    variable name) rather than credentials or live provider clients. A parse error of a config
    hides the values written in it but keeps each validator's message as written, so a validator
    must not quote a value that may hold a key.

    A subclass may override `adapter_capabilities` to state what its transport can do.
    The default allows images, as a custom provider did before facts were compiled,
    and claims no cut-off reports and no structured output.

    With `structured_output=True`, the provider gets the output type of the Agent or of the
    Turn in `request.response_format`, mapped to the payload of `adapter_capabilities.wire`.
    Without it, the request carries none.
    """

    # `wire` names the built-in format whose reasoning names the provider takes and, with
    # `structured_output=True`, whose structured-output payload.
    adapter_capabilities: ClassVar[AdapterCapabilities] = AdapterCapabilities(
        wire=WireFormat.OPENAI_CHAT,
        input_modalities=TEXT_AND_IMAGE,
        reports_cutoff=False,
        reports_usage=True,
        structured_output=False,
        max_tokens_required=False,
    )

    model: str
    # The Agent's output type, as the payload of `adapter_capabilities.wire`. The Agents SDK
    # writes it under the serialized config's `response_format` key, as on a built-in config;
    # `CompletionConfig`'s validator moves it here and its serializer writes it back, so a
    # subclass needs no field for it. Internal: not set by a subclass or its caller.
    _response_format: dict[str, JsonValue] | None = PrivateAttr(default=None)

    @abstractmethod
    def build_provider(self) -> CompletionProvider:
        """Build the provider this configuration describes, owning its transport."""

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs: Any) -> None:
        # Pydantic runs this once the model is built, so `model_fields` is populated.
        # `__init_subclass__` is too early: the metaclass has not collected the fields
        # yet, and the discriminator cannot be read.
        super().__pydantic_init_subclass__(**kwargs)
        if "type" not in cls.model_fields:
            return
        _register_completion_extension(cls)


# The serialized config's key for the Agent's output type, the built-in configs' field name.
_RESPONSE_FORMAT_KEY = "response_format"
_RESPONSE_FORMAT_ADAPTER: TypeAdapter[dict[str, JsonValue] | None] = TypeAdapter(
    dict[str, JsonValue] | None
)


def declares_response_format_field(config_cls: type[CompletionConfigBase]) -> bool:
    """Whether a field of the config reads the payload's `response_format` key, by name or alias."""

    return any(
        _reads_response_format_key(alias)
        for name, field in config_cls.model_fields.items()
        for alias in (name, field.alias, field.validation_alias)
    )


def completion_config_keys(config_cls: type[BaseModel]) -> frozenset[str]:
    """The keys a serialized config of `config_cls` takes: its fields, by name, alias or
    validation alias, and the Agent's output type, `response_format`, which an extension config
    keeps apart and its serialization writes back."""

    return frozenset(
        key
        for name, field in config_cls.model_fields.items()
        for alias in (name, field.alias, field.validation_alias)
        for key in _alias_keys(alias)
    ) | {_RESPONSE_FORMAT_KEY}


def _alias_keys(alias: object) -> frozenset[str]:
    """The top-level keys an alias reads: itself, a path's start, or each choice's."""

    if isinstance(alias, AliasChoices):
        return frozenset(key for choice in alias.choices for key in _alias_keys(choice))
    if isinstance(alias, AliasPath):
        return _alias_keys(alias.path[0]) if alias.path else frozenset()
    return frozenset((alias,)) if isinstance(alias, str) else frozenset()


def _reads_response_format_key(alias: object) -> bool:
    """Whether an alias reads the `response_format` key, alone, as a path's start or a choice."""

    if isinstance(alias, AliasChoices):
        return any(_reads_response_format_key(choice) for choice in alias.choices)
    if isinstance(alias, AliasPath):
        return alias.path[:1] == [_RESPONSE_FORMAT_KEY]
    return alias == _RESPONSE_FORMAT_KEY


def _validate_completion_extension(
    config_cls: type[CompletionConfigBase], value: object
) -> CompletionConfigBase:
    """Validate a payload, moving its `response_format` key to the config's private format.

    A subclass with its own field for the key, by name or alias, keeps the key as that field.
    """

    if (
        not isinstance(value, Mapping)
        or _RESPONSE_FORMAT_KEY not in value
        or declares_response_format_field(config_cls)
    ):
        return config_cls.model_validate(value)
    payload = {key: item for key, item in value.items() if key != _RESPONSE_FORMAT_KEY}
    response_format = _RESPONSE_FORMAT_ADAPTER.validate_python(value[_RESPONSE_FORMAT_KEY])
    config = config_cls.model_validate(payload)
    config._response_format = response_format
    return config


def _completion_extension_response_format(
    config: CompletionConfigBase,
) -> dict[str, JsonValue] | None:
    """Return the Agent's output type the config carries, or None."""

    return config._response_format


def _dump_completion_extension(
    config: CompletionConfigBase, *, mode: str, context: Any
) -> dict[str, Any]:
    """Dump the config, with the Agent's output type under `response_format` when set."""

    payload = config.model_dump(mode=mode, context=context)
    if config._response_format is not None:
        payload[_RESPONSE_FORMAT_KEY] = config._response_format
    return payload


class UnsupportedCompletionProviderError(ValueError):
    """Raised for a completion `type` that is neither built-in nor registered."""

    def __init__(self, type_value: str) -> None:
        super().__init__(
            f"Unsupported completion provider type {type_value!r}. If this is a custom "
            "provider, import the module that defines its CompletionConfigBase subclass "
            "before parsing or building it. Registration is process-local: every process "
            "that constructs a Session using this provider, including a Workflow worker, "
            "must import that module."
        )
        self.type_value = type_value


_REGISTRY: dict[str, type[CompletionConfigBase]] = {}


def _register_completion_extension(config_cls: type[CompletionConfigBase]) -> None:
    """Add a validated config class to the process-local extension registry.

    `config_cls` must be a concrete `CompletionConfigBase` subclass declaring
    `type` as a single-value `Literal[str]` that no built-in already owns.
    Idempotent for the same class; raises if another extension already claimed
    the same `type`.
    """

    if not (isinstance(config_cls, type) and issubclass(config_cls, CompletionConfigBase)):
        raise TypeError(
            f"{getattr(config_cls, '__name__', config_cls)!r} must subclass CompletionConfigBase"
        )
    type_field = config_cls.model_fields.get("type")
    literal_args = () if type_field is None else get_args(type_field.annotation)
    if len(literal_args) != 1 or not isinstance(literal_args[0], str):
        raise ValueError(
            f"{config_cls.__name__} must declare 'type' as a single-value "
            "Literal[str] discriminator"
        )
    type_value = literal_args[0]
    if not _RESERVED_TYPES:
        # Read through the lazy `completion` package so any workflow sandbox passes the
        # import through instead of loading a sandbox-local copy of `config`.
        _ = completion.parse_completion_config
    if type_value in _RESERVED_TYPES:
        raise ValueError(
            f"{type_value!r} is a built-in completion provider type and cannot be overridden"
        )
    if inspect.isabstract(config_cls):
        missing = ", ".join(sorted(config_cls.__abstractmethods__))
        raise ValueError(f"{config_cls.__name__} is abstract; it must implement {missing}")
    existing = _REGISTRY.get(type_value)
    if existing is not None and existing is not config_cls:
        raise ValueError(
            f"completion provider type {type_value!r} is already registered to {existing.__name__}"
        )
    _REGISTRY[type_value] = config_cls


def resolve_completion_extension(type_value: str) -> type[CompletionConfigBase] | None:
    """Look up a registered extension config class by its `type` discriminator."""

    return _REGISTRY.get(type_value)


__all__ = [
    "CompletionConfigBase",
    "UnsupportedCompletionProviderError",
    "completion_config_keys",
    "declares_response_format_field",
    "resolve_completion_extension",
]
