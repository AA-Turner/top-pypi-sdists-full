from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_webhook_write_status import BoardWebhookWriteStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardWebhookWrite")


@_attrs_define
class BoardWebhookWrite:
    """
    Attributes:
        name (str):
        url (str): HTTPS only. Private and link-local addresses are refused when the socket opens, not when you save.
        events (list[str] | Unset): Empty means every event this board emits.
        status (BoardWebhookWriteStatus | Unset):
    """

    name: str
    url: str
    events: list[str] | Unset = UNSET
    status: BoardWebhookWriteStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        url = self.url

        events: list[str] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = self.events

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "url": url,
            }
        )
        if events is not UNSET:
            field_dict["events"] = events
        if status is not UNSET:
            field_dict["status"] = status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        url = d.pop("url")

        events = cast(list[str], d.pop("events", UNSET))

        _status = d.pop("status", UNSET)
        status: BoardWebhookWriteStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = BoardWebhookWriteStatus(_status)

        board_webhook_write = cls(
            name=name,
            url=url,
            events=events,
            status=status,
        )

        board_webhook_write.additional_properties = d
        return board_webhook_write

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
