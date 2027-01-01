from __future__ import annotations

from typing import overload

from mistralai.workflows.plugins.triggers._keys._common import parts, require, unsupported
from mistralai.workflows.plugins.triggers.models.lucca import Event


@overload
def resource_key(event: Event, /) -> dict[str, str]: ...
@overload
def resource_key(*, resource_type: str, resource_id: str) -> dict[str, str]: ...
def resource_key(
    event: Event | None = None, /, *, resource_type: str | None = None, resource_id: str | None = None
) -> dict[str, str]:
    """A Lucca resource (an employee, a department, ...), from any of its events or from its type and id."""
    type_, id_ = parts("resource_key", event, _resource, resource_type=resource_type, resource_id=resource_id)
    return {"lucca_resource": f"{type_.lower()}/{id_}"}


def _resource(event: Event) -> tuple[str, str]:
    if not isinstance(event, Event):
        raise unsupported("resource_key", event)
    data = event.body.data
    return require(event, "body.data.type", data.type), require(event, "body.data.id", data.id)
