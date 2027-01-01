from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any


class MissingRoutingKey(ValueError):
    """The event doesn't carry the entity a routing key builder needs."""

    def __init__(self, event: object, reason: str) -> None:
        super().__init__(f"Cannot build the routing key of {type(event).__name__}: {reason}")


def require(event: object, field: str, value: str | None) -> str:
    if value is None or not value.strip():
        raise MissingRoutingKey(event, f"no {field}")
    return value


def unsupported(builder: str, event: object, hint: str | None = None) -> TypeError:
    message = f"{builder}() does not accept {type(event).__name__}"
    return TypeError(f"{message}: {hint}" if hint else message)


def parts(
    builder: str,
    event: object | None,
    from_event: Callable[[Any], tuple[str, ...]],
    **values: str | int | None,
) -> tuple[str, ...]:
    """Returns the key parts from the event, or from the plain values when no event is given."""
    names = ", ".join(values)
    if event is not None:
        if any(value is not None for value in values.values()):
            raise TypeError(f"{builder}() takes an event or {names}, not both")
        return from_event(event)
    if any(value is None for value in values.values()):
        raise TypeError(f"{builder}() needs an event or all of {names}")
    return tuple(_plain(builder, name, value) for name, value in values.items())


def _plain(builder: str, name: str, value: str | int | None) -> str:
    # Padded values would build a key that never matches the one built from events.
    if isinstance(value, str) and value.strip() and value == value.strip():
        return value
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return str(value)
    raise ValueError(f"{builder}() got an invalid {name}: {value!r}")


def canonical_uuid(builder: str, event: object | None, value: str) -> str:
    # Notion URLs carry dashless ids and Linear users may pass an identifier such as ENG-123 instead of the id:
    # both would build a key that never matches the one built from events.
    try:
        return str(uuid.UUID(value))
    except ValueError:
        if event is not None:
            raise MissingRoutingKey(event, f"{value!r} is not a UUID") from None
        raise ValueError(f"{builder}() expects a UUID, got {value!r}") from None
