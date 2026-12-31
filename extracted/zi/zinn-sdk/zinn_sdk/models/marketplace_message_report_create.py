from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_message_report_reason import MarketplaceMessageReportReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceMessageReportCreate")


@_attrs_define
class MarketplaceMessageReportCreate:
    """
    Attributes:
        reason (MarketplaceMessageReportReason):
        text (str | Unset):
        message_id (UUID | Unset): One message of the other side. Leave it out to report the person.
    """

    reason: MarketplaceMessageReportReason
    text: str | Unset = UNSET
    message_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason.value

        text = self.text

        message_id: str | Unset = UNSET
        if not isinstance(self.message_id, Unset):
            message_id = str(self.message_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if message_id is not UNSET:
            field_dict["message_id"] = message_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = MarketplaceMessageReportReason(d.pop("reason"))

        text = d.pop("text", UNSET)

        _message_id = d.pop("message_id", UNSET)
        message_id: UUID | Unset
        if isinstance(_message_id, Unset):
            message_id = UNSET
        else:
            message_id = UUID(_message_id)

        marketplace_message_report_create = cls(
            reason=reason,
            text=text,
            message_id=message_id,
        )

        marketplace_message_report_create.additional_properties = d
        return marketplace_message_report_create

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
