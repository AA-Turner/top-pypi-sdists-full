"""Custom events that a capability shows in the chat.

A custom event here is a CUSTOM AG-UI event whose value carries the
``agent_id`` it belongs to and a short ``text`` that Studio sends back as
history, so the model can read what the user saw. The core streams the event
without knowing its name. It saves the event as a row whose role is the event's
name, with the value as a flat payload, like the ``plan`` and ``skill`` rows, so
a reload shows it again.

A custom event reaches the chat in one of two ways:

- A tool returns ``ToolReturn(metadata=[custom_event(...)])``. pydantic-ai keeps
  the metadata in the run's history and never sends it to the model, so the
  event costs no prompt tokens.
- A :class:`CustomEventOutputs` capability ends the run through one of its
  output tools, whose output is a :class:`CustomEventOutput` that builds its own
  event. The output tool's own calls and results never reach the client or the
  thread store.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, ClassVar, Protocol, runtime_checkable

from pydantic import BaseModel
from pydantic_ai import ToolOutput
from pydantic_ai.messages import ERROR_OUTCOMES, ToolReturnPart

from rasa.builder.copilot.pydantic_ai import ag_ui_events


class CustomEventOutput(BaseModel, ABC):
    """A run output that the chat shows as the CUSTOM event ``event_name``.

    The event's value is the model's own fields. The stream and the thread
    store each build the event from the same output, so ``text`` must be pure.

    The model never reads custom event rows. On the next run the host must send
    ``text`` back as an assistant message, or the model does not know that the
    card was shown; the run request keeps only user, assistant and system
    messages.
    """

    event_name: ClassVar[str]

    @abstractmethod
    def text(self) -> str:
        """Return a short, readable summary of the card for the chat history."""

    def event(self, agent_id: str) -> dict[str, Any]:
        """Build the CUSTOM event for the agent it belongs to."""
        return custom_event(
            self.event_name,
            self.model_dump(mode="json", exclude_none=True),
            agent_id=agent_id,
            text=self.text(),
        )


@runtime_checkable
class CustomEventOutputs(Protocol):
    """A capability that can end a run with a :class:`CustomEventOutput`.

    Each output type needs a unique ``name``: the core hides the calls of an
    output tool by that name.

    The core finds a custom event capability by its methods when the runtime is
    built, so register the capability itself: inside ``DynamicCapability`` or
    another wrapper the core never sees it. For the same reason, switch it off
    for a run with ``prepare_output_tools``, not by returning another
    capability or ``None`` from ``for_run``: the core adds its output types to
    every run.
    """

    def custom_event_output_types(self) -> list[ToolOutput[Any]]:
        """Return the output tools that end a run with one of these outputs."""
        ...


def custom_event(
    name: str, value: dict[str, Any], *, agent_id: str, text: str
) -> dict[str, Any]:
    """Build the CUSTOM event for one custom event.

    Args:
        name: The event name that Studio keys on.
        value: The event's own payload.
        agent_id: The agent the event belongs to.
        text: A short, readable summary of the card for the chat history.
    """
    return ag_ui_events.custom(name, {**value, "agent_id": agent_id, "text": text})


def tool_custom_events(part: object) -> list[dict[str, Any]]:
    """Return the custom events that a successful tool result carries.

    Only CUSTOM events with a string name pass, so other tool metadata (an MCP
    tool's, for example) never reaches the client.
    """
    # A retried or failed call also arrives as a ToolReturnPart.
    if (
        not isinstance(part, ToolReturnPart)
        or part.outcome in ERROR_OUTCOMES
        or not isinstance(part.metadata, list)
    ):
        return []
    return [item for item in part.metadata if is_custom_event(item)]


def persisted_custom_event_row(event: dict[str, Any], row_id: str) -> dict[str, Any]:
    """Build the thread row that shows a custom event again after a reload."""
    return {**event["value"], "id": row_id, "role": event["name"]}


def custom_event_outputs_of(
    capabilities: Sequence[object],
) -> tuple[CustomEventOutputs, ...]:
    """Return the capabilities that end runs with custom events.

    Raises:
        ValueError: An output type has no name, or two output types share one.
    """
    custom_event_outputs = tuple(
        capability
        for capability in capabilities
        if isinstance(capability, CustomEventOutputs)
    )
    names = [
        output_type.name
        for output_type in custom_event_output_types_of(custom_event_outputs)
    ]
    if None in names:
        raise ValueError("Every custom event output type needs a name.")
    if len(names) != len(set(names)):
        raise ValueError(f"Custom event output types share a name: {names}.")
    return custom_event_outputs


def custom_event_output_types_of(
    custom_event_outputs: Sequence[CustomEventOutputs],
) -> list[ToolOutput[Any]]:
    """Return the output types that the run adds next to ``str``."""
    return [
        output_type
        for custom_event_output in custom_event_outputs
        for output_type in custom_event_output.custom_event_output_types()
    ]


def output_tool_names(
    custom_event_outputs: Sequence[CustomEventOutputs],
) -> frozenset[str]:
    """Return the names of the output tools whose calls the client never sees."""
    return frozenset(
        output_type.name
        for output_type in custom_event_output_types_of(custom_event_outputs)
        if output_type.name is not None
    )


def output_custom_event(output: object, agent_id: str) -> dict[str, Any] | None:
    """Return the custom event for a run's output, or None for any other output."""
    if not isinstance(output, CustomEventOutput):
        return None
    return output.event(agent_id)


def is_custom_event(item: object) -> bool:
    """Return whether *item* is a CUSTOM event with a string name and a dict value."""
    return (
        isinstance(item, dict)
        and item.get("type") == "CUSTOM"
        and isinstance(item.get("name"), str)
        and isinstance(item.get("value"), dict)
    )
