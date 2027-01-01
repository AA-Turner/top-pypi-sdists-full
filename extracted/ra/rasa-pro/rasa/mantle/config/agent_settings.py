"""Agent settings that skill conditions can read.

Conditions read ``agent.yml`` values as ``agent.<path>``, with the same path as
in ``agent.yml``, for example ``agent.voice.max_silence_check_ins``. Every field
of :class:`~rasa.mantle.config.agent_spec.AgentSpec` that holds a single value
(a number, text, or true/false) is readable. Sections, lists and mappings are
not, because a condition only compares single values.

Settings are not memory: they come from ``agent.yml``, do not change during a
conversation, and are never written to the tracker.
"""

from __future__ import annotations

import functools
import types
import typing
from collections.abc import Iterator
from typing import TYPE_CHECKING, Any, Literal, Union

from pydantic import BaseModel, RootModel

if TYPE_CHECKING:
    from rasa.mantle.config.agent_spec import AgentSpec

# First name of a setting reference in a condition: ``agent.<path>``.
AGENT_SETTINGS_ROOT = "agent"

_SINGLE_VALUE_TYPES: tuple[type, ...] = (bool, int, float, str)


def agent_setting_key(path: str) -> str:
    """Return the condition value key for an ``agent.yml`` *path*.

    Example: ``voice.max_silence_check_ins`` gives
    ``agent.voice.max_silence_check_ins``.
    """
    return f"{AGENT_SETTINGS_ROOT}.{path}"


@functools.cache
def readable_agent_setting_paths() -> frozenset[str]:
    """Return every ``agent.yml`` path a condition can read.

    Worked out once from the fields of ``AgentSpec``.
    """
    # Imported here: agent_spec imports the memory manager, which imports the
    # condition module that uses this one.
    from rasa.mantle.config.agent_spec import AgentSpec

    return frozenset(_single_value_paths(AgentSpec, prefix=""))


def readable_agent_setting_values(agent: AgentSpec) -> dict[str, Any]:
    """Return every readable setting of *agent*, keyed by :func:`agent_setting_key`.

    A setting inside an optional section that is not set reads as ``None``.
    """
    return {
        agent_setting_key(path): _value_at(agent, path)
        for path in readable_agent_setting_paths()
    }


def _single_value_paths(model: type[BaseModel], prefix: str) -> Iterator[str]:
    """Yield the path of every single-value field in *model* and its sections."""
    for name, field in model.model_fields.items():
        path = f"{prefix}{name}"
        annotation = _without_none(field.annotation)
        if _is_section(annotation):
            yield from _single_value_paths(annotation, prefix=f"{path}.")
        elif _is_single_value(annotation):
            yield path


def _without_none(annotation: Any) -> Any:
    """Return the type of an optional field without ``None``."""
    if typing.get_origin(annotation) not in (Union, types.UnionType):
        return annotation
    types_without_none = [
        member for member in typing.get_args(annotation) if member is not type(None)
    ]
    if len(types_without_none) == 1:
        return types_without_none[0]
    return annotation


def _is_section(annotation: Any) -> bool:
    """Return whether *annotation* is a nested settings section."""
    return (
        isinstance(annotation, type)
        and issubclass(annotation, BaseModel)
        and not issubclass(annotation, RootModel)
    )


def _is_single_value(annotation: Any) -> bool:
    """Return whether *annotation* holds one number, text or true/false value.

    A text or number enum counts: its members compare equal to their values.
    """
    if typing.get_origin(annotation) is Literal:
        return all(
            isinstance(option, _SINGLE_VALUE_TYPES)
            for option in typing.get_args(annotation)
        )
    return isinstance(annotation, type) and issubclass(annotation, _SINGLE_VALUE_TYPES)


def _value_at(agent: AgentSpec, path: str) -> Any:
    """Return the value at *path* in *agent*, or ``None`` under an unset section."""
    value: Any = agent
    for name in path.split("."):
        if value is None:
            return None
        value = getattr(value, name)
    return value
