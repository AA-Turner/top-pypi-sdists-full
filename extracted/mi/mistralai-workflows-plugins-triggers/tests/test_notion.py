from functools import partial
from typing import Any

from _key_cases import ErrorCase, key_tests, same_key

from mistralai.workflows.plugins.triggers import MissingRoutingKey, notion


def _payload(body: Any) -> dict[str, Any]:
    return {"method": "POST", "headers": {"content-type": "application/json"}, "query_params": {}, "body": body}


def _notion_body(event_type: str, **fields: Any) -> dict[str, Any]:
    return {
        "id": "367cba44-b6f3-4c92-81e7-6a2e9659efd4",
        "timestamp": "2026-10-15T12:00:00.000Z",
        "workspace_id": "13950b26-c203-4f3b-b97d-93ec06319565",
        "subscription_id": "29d75c0d-5546-4414-8459-7b7a92f1fc4b",
        "integration_id": "0ef2d2d5-1e4c-4c5b-8d0b-d1e4cb0a8b0f",
        "type": event_type,
        "entity": {"id": "153104cd-477e-809d-8dc4-ff2d96ae3090", "type": "page"},
        "data": {"parent": {"id": "13950b26-c203-4f3b-b97d-93ec06319565", "type": "space"}},
        "attempt_number": 1,
        **fields,
    }


_PAGE_ID = "153104cd-477e-809d-8dc4-ff2d96ae3090"
_ENTITY_ID = "263104cd-477e-80ef-8afe-c488d39a5cdb"


def _notion(event_type: str, **fields: Any) -> notion.Event:
    return notion.Event.model_validate(_payload(_notion_body(event_type, **fields)))


def _entity_event(event_type: str, entity_type: str) -> notion.Event:
    return _notion(event_type, entity={"id": _ENTITY_ID, "type": entity_type})


def _comment(event_type: str, data: dict[str, Any]) -> notion.Event:
    return _notion(event_type, entity={"id": "0ef104cd-477e-80e1-8571-cfd10e92339a", "type": "comment"}, data=data)


_BLOCK_PARENT = {"id": "153104cd-477e-803a-88dc-caececf26478", "type": "block"}


_PAGE_KEY = {"notion_page": _PAGE_ID}
_PAGE_PARENT = {"id": _PAGE_ID, "type": "page"}

_DASHLESS_PAGE_ID = _PAGE_ID.replace("-", "")
_DATABASE = _entity_event("database.created", "database")
_DATA_SOURCE = _entity_event("data_source.content_updated", "data_source")
_COMMENT_WITHOUT_PAGE = _comment("comment.created", {"parent": _BLOCK_PARENT})
# A linked database's events carry the block that shows it.
_LINKED_DATABASE = _entity_event("database.created", "block")

TestKeys = key_tests(
    [
        *same_key(
            notion.page_key,
            _PAGE_KEY,
            _notion("page.created"),
            _notion("page.content_updated"),
            _comment("comment.created", {"page_id": _PAGE_ID, "parent": _PAGE_PARENT}),
            _comment("comment.deleted", {"page_id": _PAGE_ID, "parent": _BLOCK_PARENT}),
            page_id=_DASHLESS_PAGE_ID,
        ),
        *same_key(notion.database_key, {"notion_database": _ENTITY_ID}, _DATABASE, database_id=_ENTITY_ID.upper()),
        *same_key(notion.data_source_key, {"notion_data_source": _ENTITY_ID}, _DATA_SOURCE, data_source_id=_ENTITY_ID),
        *same_key(
            notion.file_upload_key,
            {"notion_file_upload": _ENTITY_ID},
            _entity_event("file_upload.completed", "file_upload"),
            file_upload_id=_ENTITY_ID.replace("-", ""),
        ),
    ],
    [
        ErrorCase(
            partial(notion.page_key, _DATABASE), TypeError, r"DatabaseCreated: expects a page\.\* or comment\.\* event"
        ),
        # `data_source` starts like `database` but is another resource.
        ErrorCase(partial(notion.database_key, _DATA_SOURCE), TypeError, r"expects a database\.\* event"),
        ErrorCase(partial(notion.data_source_key, _DATABASE), TypeError, r"expects a data_source\.\* event"),
        ErrorCase(
            partial(notion.file_upload_key, _notion("page.created")), TypeError, r"expects a file_upload\.\* event"
        ),
        ErrorCase(partial(notion.page_key, _COMMENT_WITHOUT_PAGE), MissingRoutingKey, "no body.data.page_id"),
        ErrorCase(
            partial(notion.page_key, _comment("comment.created", {"page_id": 42})),
            MissingRoutingKey,
            "no body.data.page_id",
        ),
        ErrorCase(
            partial(notion.database_key, _LINKED_DATABASE), MissingRoutingKey, "its entity is a block, not a database"
        ),
    ],
)
