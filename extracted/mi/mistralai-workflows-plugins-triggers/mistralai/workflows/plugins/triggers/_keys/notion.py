from __future__ import annotations

from typing import overload

from mistralai.workflows.plugins.triggers._keys._common import (
    MissingRoutingKey,
    canonical_uuid,
    parts,
    require,
    unsupported,
)
from mistralai.workflows.plugins.triggers.models.notion import Event


@overload
def page_key(event: Event, /) -> dict[str, str]: ...
@overload
def page_key(*, page_id: str) -> dict[str, str]: ...
def page_key(event: Event | None = None, /, *, page_id: str | None = None) -> dict[str, str]:
    """A page, from its ``page.*`` events and its ``comment.*`` events, or from its id (with or without dashes)."""
    (value,) = parts("page_key", event, _page, page_id=page_id)
    return {"notion_page": canonical_uuid("page_key", event, value)}


@overload
def database_key(event: Event, /) -> dict[str, str]: ...
@overload
def database_key(*, database_id: str) -> dict[str, str]: ...
def database_key(event: Event | None = None, /, *, database_id: str | None = None) -> dict[str, str]:
    """A database, from its ``database.*`` events or from its id. Data sources have :func:`data_source_key`."""
    (value,) = parts("database_key", event, lambda e: _entity("database_key", "database", e), database_id=database_id)
    return {"notion_database": canonical_uuid("database_key", event, value)}


@overload
def data_source_key(event: Event, /) -> dict[str, str]: ...
@overload
def data_source_key(*, data_source_id: str) -> dict[str, str]: ...
def data_source_key(event: Event | None = None, /, *, data_source_id: str | None = None) -> dict[str, str]:
    """A data source, from its ``data_source.*`` events, which don't carry their database, or from its id."""
    (value,) = parts(
        "data_source_key", event, lambda e: _entity("data_source_key", "data_source", e), data_source_id=data_source_id
    )
    return {"notion_data_source": canonical_uuid("data_source_key", event, value)}


@overload
def file_upload_key(event: Event, /) -> dict[str, str]: ...
@overload
def file_upload_key(*, file_upload_id: str) -> dict[str, str]: ...
def file_upload_key(event: Event | None = None, /, *, file_upload_id: str | None = None) -> dict[str, str]:
    """A file upload, e.g. to wait for it to complete, from its ``file_upload.*`` events or from its id."""
    (value,) = parts(
        "file_upload_key", event, lambda e: _entity("file_upload_key", "file_upload", e), file_upload_id=file_upload_id
    )
    return {"notion_file_upload": canonical_uuid("file_upload_key", event, value)}


def _page(event: Event) -> tuple[str]:
    if _resource(event) == "page":
        return _entity("page_key", "page", event)
    if _resource(event) != "comment":
        raise unsupported(
            "page_key", event, "expects a page.* or comment.* event" if isinstance(event, Event) else None
        )
    # A comment's entity is the comment itself, and its parent can be a block: the page is only in `data`.
    page_id = event.body.data.get("page_id")
    return (require(event, "body.data.page_id", page_id if isinstance(page_id, str) else None),)


def _entity(builder: str, resource: str, event: Event) -> tuple[str]:
    # The resource is the whole first segment of the type: `data_source.*` never matches `database`.
    if _resource(event) != resource:
        raise unsupported(builder, event, f"expects a {resource}.* event" if isinstance(event, Event) else None)
    # A linked database's events carry the block that shows it, not the database.
    if event.body.entity.type != resource:
        raise MissingRoutingKey(event, f"its entity is a {event.body.entity.type}, not a {resource}")
    return (require(event, "body.entity.id", event.body.entity.id),)


def _resource(event: Event) -> str | None:
    if not isinstance(event, Event):
        return None
    event_type: str = event.body.type
    return event_type.partition(".")[0]
