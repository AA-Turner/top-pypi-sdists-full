from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mail_relay_event_batch_events_item_data import MailRelayEventBatchEventsItemData


T = TypeVar("T", bound="MailRelayEventBatchEventsItem")


@_attrs_define
class MailRelayEventBatchEventsItem:
    """
    Attributes:
        type_ (str):  Example: delivery.dsn-perm-fail.
        created_at (datetime.datetime):
        data (MailRelayEventBatchEventsItemData):
        id (str | Unset):
    """

    type_: str
    created_at: datetime.datetime
    data: MailRelayEventBatchEventsItemData
    id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        created_at = self.created_at.isoformat()

        data = self.data.to_dict()

        id = self.id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "createdAt": created_at,
                "data": data,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mail_relay_event_batch_events_item_data import MailRelayEventBatchEventsItemData  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        data = MailRelayEventBatchEventsItemData.from_dict(d.pop("data"))

        id = d.pop("id", UNSET)

        mail_relay_event_batch_events_item = cls(
            type_=type_,
            created_at=created_at,
            data=data,
            id=id,
        )

        mail_relay_event_batch_events_item.additional_properties = d
        return mail_relay_event_batch_events_item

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
