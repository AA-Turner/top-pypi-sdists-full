from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_post_state import StatusPagePostState
from ..types import UNSET, Unset

T = TypeVar("T", bound="StatusPageSnapshotPostsItemUpdatesItem")


@_attrs_define
class StatusPageSnapshotPostsItemUpdatesItem:
    """
    Attributes:
        state (StatusPagePostState | Unset):
        body (str | Unset):
        at (datetime.datetime | Unset):
    """

    state: StatusPagePostState | Unset = UNSET
    body: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        body = self.body

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if state is not UNSET:
            field_dict["state"] = state
        if body is not UNSET:
            field_dict["body"] = body
        if at is not UNSET:
            field_dict["at"] = at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _state = d.pop("state", UNSET)
        state: StatusPagePostState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = StatusPagePostState(_state)

        body = d.pop("body", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        status_page_snapshot_posts_item_updates_item = cls(
            state=state,
            body=body,
            at=at,
        )

        status_page_snapshot_posts_item_updates_item.additional_properties = d
        return status_page_snapshot_posts_item_updates_item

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
