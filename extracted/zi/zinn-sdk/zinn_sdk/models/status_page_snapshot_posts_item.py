from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_post_state import StatusPagePostState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.status_page_snapshot_posts_item_updates_item import StatusPageSnapshotPostsItemUpdatesItem


T = TypeVar("T", bound="StatusPageSnapshotPostsItem")


@_attrs_define
class StatusPageSnapshotPostsItem:
    """
    Attributes:
        title (str | Unset):
        state (StatusPagePostState | Unset):
        created_at (datetime.datetime | Unset):
        resolved_at (datetime.datetime | None | Unset):
        updates (list[StatusPageSnapshotPostsItemUpdatesItem] | Unset):
    """

    title: str | Unset = UNSET
    state: StatusPagePostState | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    updates: list[StatusPageSnapshotPostsItemUpdatesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        updates: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.updates, Unset):
            updates = []
            for updates_item_data in self.updates:
                updates_item = updates_item_data.to_dict()
                updates.append(updates_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if title is not UNSET:
            field_dict["title"] = title
        if state is not UNSET:
            field_dict["state"] = state
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if updates is not UNSET:
            field_dict["updates"] = updates

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_snapshot_posts_item_updates_item import StatusPageSnapshotPostsItemUpdatesItem  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title", UNSET)

        _state = d.pop("state", UNSET)
        state: StatusPagePostState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = StatusPagePostState(_state)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        _updates = d.pop("updates", UNSET)
        updates: list[StatusPageSnapshotPostsItemUpdatesItem] | Unset = UNSET
        if _updates is not UNSET:
            updates = []
            for updates_item_data in _updates:
                updates_item = StatusPageSnapshotPostsItemUpdatesItem.from_dict(updates_item_data)

                updates.append(updates_item)

        status_page_snapshot_posts_item = cls(
            title=title,
            state=state,
            created_at=created_at,
            resolved_at=resolved_at,
            updates=updates,
        )

        status_page_snapshot_posts_item.additional_properties = d
        return status_page_snapshot_posts_item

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
