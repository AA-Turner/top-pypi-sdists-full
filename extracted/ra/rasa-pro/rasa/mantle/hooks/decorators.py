"""Hook registration decorators.

Decorators attach point, lane, and timeout metadata as function attributes.
They do not wrap the builder function — mirroring ``rasa.mantle.tools.decorator``.

Public ``on_*`` / ``modify_*`` callables are generated from
:data:`~rasa.mantle.hooks.points.HOOK_POINT_SPECS` so point names exist in one
place only.
"""

from __future__ import annotations

from typing import Awaitable, Callable, Protocol, TypeVar

from rasa.mantle.hooks.constants import (
    HOOK_LANE_ATTR,
    HOOK_POINT_ATTR,
    HOOK_STREAM_BY_SENTENCE_ATTR,
    HOOK_TIMEOUT_MS_ATTR,
    POINT_OUTGOING_MESSAGE,
)
from rasa.mantle.hooks.points import HOOK_POINT_SPECS
from rasa.mantle.hooks.types import MODIFY_LANE, OBSERVE_LANE, HookLane

HookFunction = Callable[..., Awaitable[object]]
HookFunctionT = TypeVar("HookFunctionT", bound=HookFunction)


class HookDecoratorFactory(Protocol):
    """A hook decorator with its options, such as ``@modify_incoming_message()``."""

    def __call__(
        self, *, timeout_ms: int | None = None
    ) -> Callable[[HookFunctionT], HookFunctionT]:
        """Return the decorator that registers a hook."""
        ...


class OutgoingModifierDecoratorFactory(Protocol):
    """``modify_outgoing_message``, which also takes ``stream_by_sentence``."""

    def __call__(
        self, *, timeout_ms: int | None = None, stream_by_sentence: bool = False
    ) -> Callable[[HookFunctionT], HookFunctionT]:
        """Return the decorator that registers a hook."""
        ...


def _is_hook_function(func: object) -> bool:
    return callable(func) and hasattr(func, HOOK_POINT_ATTR)


def _make_decorator(
    point: str,
    lane: HookLane,
    default_timeout_ms: int,
) -> HookDecoratorFactory:
    def hook_decorator(
        *, timeout_ms: int | None = None
    ) -> Callable[[HookFunctionT], HookFunctionT]:
        resolved_timeout_ms = default_timeout_ms if timeout_ms is None else timeout_ms

        def attach_hook_metadata(func: HookFunctionT) -> HookFunctionT:
            setattr(func, HOOK_POINT_ATTR, point)
            setattr(func, HOOK_LANE_ATTR, lane)
            setattr(func, HOOK_TIMEOUT_MS_ATTR, resolved_timeout_ms)
            return func

        return attach_hook_metadata

    hook_decorator.__doc__ = (
        f"Register an {lane} hook for the {point!r} insertion point. "
        f"Default timeout: {default_timeout_ms} ms."
    )
    return hook_decorator


def _with_stream_by_sentence(
    factory: HookDecoratorFactory,
) -> OutgoingModifierDecoratorFactory:
    """Add the ``stream_by_sentence`` option to a modify decorator."""

    def hook_decorator(
        *, timeout_ms: int | None = None, stream_by_sentence: bool = False
    ) -> Callable[[HookFunctionT], HookFunctionT]:
        attach_hook_metadata = factory(timeout_ms=timeout_ms)

        def attach_stream_option(func: HookFunctionT) -> HookFunctionT:
            setattr(func, HOOK_STREAM_BY_SENTENCE_ATTR, stream_by_sentence)
            return attach_hook_metadata(func)

        return attach_stream_option

    hook_decorator.__doc__ = (
        f"{factory.__doc__} The hook runs once on the whole model reply. With "
        "``stream_by_sentence=True`` it runs on each sentence as the reply is "
        "written, which delays the first words of a reply."
    )
    return hook_decorator


def _build_public_decorators() -> dict[str, HookDecoratorFactory]:
    decorators_by_name: dict[str, HookDecoratorFactory] = {}
    for point_name, point_spec in HOOK_POINT_SPECS.items():
        decorators_by_name[point_spec.observe_decorator] = _make_decorator(
            point_name,
            OBSERVE_LANE,
            point_spec.default_timeout_observe,
        )
        if point_spec.modify_decorator is not None:
            decorators_by_name[point_spec.modify_decorator] = _make_decorator(
                point_name,
                MODIFY_LANE,
                point_spec.default_timeout_modify,
            )
    outgoing_modifier = HOOK_POINT_SPECS[POINT_OUTGOING_MESSAGE].modify_decorator
    if outgoing_modifier is not None:
        decorators_by_name[outgoing_modifier] = _outgoing_modifier_decorator()
    return decorators_by_name


def _outgoing_modifier_decorator() -> OutgoingModifierDecoratorFactory:
    """Build ``modify_outgoing_message`` with the outgoing point's default timeout."""
    point_spec = HOOK_POINT_SPECS[POINT_OUTGOING_MESSAGE]
    return _with_stream_by_sentence(
        _make_decorator(
            POINT_OUTGOING_MESSAGE,
            MODIFY_LANE,
            point_spec.default_timeout_modify,
        )
    )


public_decorators_by_name = _build_public_decorators()


def _public_decorator(decorator_name: str) -> HookDecoratorFactory:
    """Return one catalogue decorator for explicit module-level re-exports."""
    return public_decorators_by_name[decorator_name]


on_turn_started = _public_decorator("on_turn_started")
on_turn_finished = _public_decorator("on_turn_finished")
on_incoming_message = _public_decorator("on_incoming_message")
modify_incoming_message = _public_decorator("modify_incoming_message")
on_model_request = _public_decorator("on_model_request")
modify_model_request = _public_decorator("modify_model_request")
on_model_response = _public_decorator("on_model_response")
modify_model_response = _public_decorator("modify_model_response")
on_tool_call = _public_decorator("on_tool_call")
modify_tool_call = _public_decorator("modify_tool_call")
on_tool_result = _public_decorator("on_tool_result")
modify_tool_result = _public_decorator("modify_tool_result")
on_knowledge_query = _public_decorator("on_knowledge_query")
modify_knowledge_query = _public_decorator("modify_knowledge_query")
on_knowledge_results = _public_decorator("on_knowledge_results")
modify_knowledge_results = _public_decorator("modify_knowledge_results")
on_outgoing_message = _public_decorator("on_outgoing_message")
modify_outgoing_message: OutgoingModifierDecoratorFactory = (
    _outgoing_modifier_decorator()
)

ALL_PUBLIC_DECORATORS = tuple(public_decorators_by_name.values())
