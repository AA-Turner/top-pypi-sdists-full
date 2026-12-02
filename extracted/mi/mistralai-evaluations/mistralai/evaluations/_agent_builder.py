"""The function of the user's code that builds the agent of an ``AgentSystem``.

``AgentSystem(agent=build_agent)`` reaches what an Agents SDK ``Agent`` can't change once built (its tools'
descriptions, its skills): the overrides are the function's parameters, and the run calls it with their
values. The function is read from its signature when the system is declared, never called there: an
``AgentSystem`` is declared in workflow code too, where the Agents SDK the function imports can't be.
"""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, get_type_hints

from pydantic import BaseModel
from pydantic.fields import FieldInfo

from mistralai.evaluations.optimization.search_space import Scalar


def missing_agent_attributes(value: Any) -> list[str]:
    """What ``value`` lacks of the Agent surface ``AgentSystem`` uses, told without importing the Agents SDK."""
    return [attr for attr in ("name", "run", "model_copy") if not hasattr(value, attr)]


_NO_DEFAULT: Any = inspect.Parameter.empty


@dataclass(frozen=True)
class AgentBuilder:
    """A function of the user's code that builds the agent from the run's overrides.

    It takes keyword parameters (``build_agent(*, instructions=..., lookup_order_description=...)``), or one
    parameter typed as a Pydantic model or a dataclass (``build_agent(params: SupportBotParams)``), which is
    built from the overrides. Read from its signature, never called before the run: an ``AgentSystem`` is
    declared in workflow code too, where the Agents SDK the function imports can't be.
    """

    function: Callable[..., Any]
    # What an override may set, and its default (``_NO_DEFAULT`` when the override is required).
    defaults: Mapping[str, Any]
    # The class of the single parameter the function takes, built from the overrides; None for keywords.
    params_class: type | None = None
    # How that parameter is passed: by keyword when it is keyword-only.
    params_keyword: str | None = None
    # A ``**kwargs`` function takes any key.
    takes_any_key: bool = False

    @classmethod
    def of_agent(cls, agent: Any) -> AgentBuilder | None:
        """The builder of ``agent`` when it is a function; None for an Agent or a deployed agent."""
        if isinstance(agent, str) or not missing_agent_attributes(agent):
            return None
        return cls.of(agent)

    @classmethod
    def of(cls, function: Callable[..., Any]) -> AgentBuilder:
        name = _function_name(function)
        try:
            signature = inspect.signature(function)
        except (TypeError, ValueError) as e:
            msg = f"AgentSystem(agent={name}): can't read the parameters of this function: {e}"
            raise TypeError(msg) from e
        parameters = [p for p in signature.parameters.values() if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD)]
        takes_any_key = any(p.kind is p.VAR_KEYWORD for p in signature.parameters.values())
        params_class = _params_class(function, parameters)
        if params_class is not None:
            (parameter,) = parameters
            keyword = parameter.name if parameter.kind is parameter.KEYWORD_ONLY else None
            return cls(function, _class_defaults(params_class), params_class, keyword)
        positional_only = [p.name for p in parameters if p.kind is p.POSITIONAL_ONLY]
        if positional_only:
            msg = (
                f"AgentSystem(agent={name}): the function gets the overrides by keyword, so its parameters "
                f"can't be positional-only ({', '.join(positional_only)})"
            )
            raise TypeError(msg)
        return cls(function, {p.name: p.default for p in parameters}, takes_any_key=takes_any_key)

    @property
    def name(self) -> str:
        return _function_name(self.function)

    @property
    def settings(self) -> set[str]:
        return set(self.defaults)

    def default(self, key: str) -> Any:
        """The value an override replaces: the default of its parameter or field (None when it has none)."""
        value = self.defaults.get(key, _NO_DEFAULT)
        if isinstance(value, _DefaultFactory):
            return value.factory()
        return None if value is _NO_DEFAULT else value

    def check_keys(self, keys: set[str]) -> None:
        """Refuse an override the function doesn't take, and a required parameter the overrides leave out."""
        unknown = sorted(keys - self.settings)
        if unknown and not self.takes_any_key:
            kind = f"fields of {self.params_class.__name__}" if self.params_class is not None else "parameters"
            msg = (
                f"Cannot override {', '.join(unknown)}: not one of the {kind} of {self.name} "
                f"({', '.join(sorted(self.settings)) or 'none'})"
            )
            raise ValueError(msg)
        missing = sorted(key for key, value in self.defaults.items() if value is _NO_DEFAULT and key not in keys)
        if missing:
            msg = f"{self.name} needs {', '.join(missing)}: give it a default, or a value in overrides"
            raise ValueError(msg)

    def build(self, values: Mapping[str, Scalar]) -> Any:
        """The agent the function builds with ``values``; the other parameters keep their defaults."""
        if self.params_class is None:
            agent = self.function(**values)
        else:
            try:
                params = _build_params(self.params_class, values)
            except (TypeError, ValueError) as e:
                msg = f"Invalid overrides for {self.params_class.__name__} of {self.name}: {e}"
                raise ValueError(msg) from e
            agent = self.function(**{self.params_keyword: params}) if self.params_keyword else self.function(params)
        missing = missing_agent_attributes(agent)
        if missing:
            msg = (
                f"AgentSystem(agent={self.name}) expects the function to return an Agents SDK Agent, "
                f"got {type(agent).__name__} (missing {', '.join(missing)})"
            )
            raise TypeError(msg)
        return agent


@dataclass(frozen=True)
class _DefaultFactory:
    """A field default made by a factory: called only to record the value an override replaces."""

    factory: Callable[..., Any]


def _pydantic_default(field: FieldInfo) -> Any:
    if field.default_factory is None:
        return field.default
    factory = field.default_factory
    if _takes_validated_data(factory):
        # Made from the other fields' values, which the run knows only once it builds the class: the
        # replaced value is recorded as unknown.
        return None
    return _DefaultFactory(factory)


def _takes_validated_data(factory: Callable[..., Any]) -> bool:
    """Whether a Pydantic default factory takes the other fields' values (``default_factory=lambda data: ...``)."""
    try:
        parameters = inspect.signature(factory).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(p.default is p.empty and p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD) for p in parameters)


def _build_params(params_class: type, values: Mapping[str, Scalar]) -> Any:
    """``params_class`` built from ``values``, keyed by field name, also for a Pydantic field with an alias."""
    if not issubclass(params_class, BaseModel):
        return params_class(**values)
    if "by_name" in inspect.signature(params_class.model_validate).parameters:
        return params_class.model_validate(dict(values), by_name=True)
    # Before Pydantic 2.11, a field with an alias is validated under its alias.
    fields = params_class.model_fields
    return params_class.model_validate({_alias(fields[key]) or key: value for key, value in values.items()})


def _alias(field: FieldInfo) -> str | None:
    if isinstance(field.validation_alias, str):
        return field.validation_alias
    return field.alias


def _function_name(function: Callable[..., Any]) -> str:
    return str(getattr(function, "__qualname__", None) or getattr(function, "__name__", None) or function)


def _params_class(function: Callable[..., Any], parameters: list[inspect.Parameter]) -> type | None:
    """The class the function's single parameter is typed as, when it is a Pydantic model or a dataclass."""
    if len(parameters) != 1:
        return None
    (parameter,) = parameters
    annotation = parameter.annotation
    if isinstance(annotation, str):
        annotation = _resolved_annotation(function, parameter.name, annotation)
    if not isinstance(annotation, type):
        return None
    if issubclass(annotation, BaseModel) or dataclasses.is_dataclass(annotation):
        return annotation
    return None


def _underlying_function(function: Callable[..., Any]) -> Any:
    """The plain function behind a partial, a bound method or a decorated function: the one with the module globals."""
    target: Any = function
    while True:
        unwrapped = getattr(target, "func", None) or getattr(target, "__func__", None)
        if unwrapped is None:
            return inspect.unwrap(target)
        target = unwrapped


def _resolved_annotation(function: Callable[..., Any], name: str, annotation: str) -> Any:
    """A postponed annotation (``from __future__ import annotations``), resolved in the function's module.

    Only this parameter's: the function's other annotations, its return type included, may name what the
    module imports only for type checkers. None when it can't be resolved: not a class to build.
    """
    holder = SimpleNamespace(__annotations__={name: annotation})
    module_globals = getattr(_underlying_function(function), "__globals__", None)
    try:
        return get_type_hints(holder, globalns=module_globals).get(name)
    except Exception:  # noqa: BLE001 - an annotation that can't be resolved is not a class to build.
        return None


def _class_defaults(params_class: type) -> dict[str, Any]:
    """The fields of a Pydantic model or a dataclass, with their defaults (``_NO_DEFAULT`` when required)."""
    if issubclass(params_class, BaseModel):
        return {
            name: _NO_DEFAULT if field.is_required() else _pydantic_default(field)
            for name, field in params_class.model_fields.items()
        }
    defaults: dict[str, Any] = {}
    fields: tuple[dataclasses.Field[Any], ...] = dataclasses.fields(params_class)  # type: ignore[arg-type]
    for field in fields:
        if not field.init:
            continue
        if field.default is not dataclasses.MISSING:
            defaults[field.name] = field.default
        elif field.default_factory is not dataclasses.MISSING:
            defaults[field.name] = _DefaultFactory(field.default_factory)
        else:
            defaults[field.name] = _NO_DEFAULT
    return defaults
