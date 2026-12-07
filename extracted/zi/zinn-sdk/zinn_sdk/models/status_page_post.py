from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_post_state import StatusPagePostState

if TYPE_CHECKING:
    from ..models.status_page_post_update import StatusPagePostUpdate


T = TypeVar("T", bound="StatusPagePost")


@_attrs_define
class StatusPagePost:
    """
    Attributes:
        id (UUID):
        page_id (UUID):
        title (str):
        state (StatusPagePostState):
        created_at (datetime.datetime):
        resolved_at (datetime.datetime | None):
        updates (list[StatusPagePostUpdate]):
    """

    id: UUID
    page_id: UUID
    title: str
    state: StatusPagePostState
    created_at: datetime.datetime
    resolved_at: datetime.datetime | None
    updates: list[StatusPagePostUpdate]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        page_id = str(self.page_id)

        title = self.title

        state = self.state.value

        created_at = self.created_at.isoformat()

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        updates = []
        for updates_item_data in self.updates:
            updates_item = updates_item_data.to_dict()
            updates.append(updates_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "page_id": page_id,
                "title": title,
                "state": state,
                "created_at": created_at,
                "resolved_at": resolved_at,
                "updates": updates,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_post_update import StatusPagePostUpdate  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        page_id = UUID(d.pop("page_id"))

        title = d.pop("title")

        state = StatusPagePostState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        updates = []
        _updates = d.pop("updates")
        for updates_item_data in _updates:
            updates_item = StatusPagePostUpdate.from_dict(updates_item_data)

            updates.append(updates_item)

        status_page_post = cls(
            id=id,
            page_id=page_id,
            title=title,
            state=state,
            created_at=created_at,
            resolved_at=resolved_at,
            updates=updates,
        )

        status_page_post.additional_properties = d
        return status_page_post

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
