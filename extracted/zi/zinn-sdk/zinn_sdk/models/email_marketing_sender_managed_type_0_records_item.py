from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_managed_type_0_records_item_status import (
    EmailMarketingSenderManagedType0RecordsItemStatus,
)
from ..models.email_marketing_sender_managed_type_0_records_item_type import (
    EmailMarketingSenderManagedType0RecordsItemType,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingSenderManagedType0RecordsItem")


@_attrs_define
class EmailMarketingSenderManagedType0RecordsItem:
    """
    Attributes:
        name (str):
        type_ (EmailMarketingSenderManagedType0RecordsItemType):
        value (str):
        purpose (str): ownership, spf, dkim, dmarc, return_path, or the provider's own label.
        required (bool):
        status (EmailMarketingSenderManagedType0RecordsItemStatus | Unset): This record's own state where the provider
            reports one (P5-016: the EU route reports DKIM and the bounce domain separately). Absent or null = not reported
            on its own; the domain `status` covers it.
    """

    name: str
    type_: EmailMarketingSenderManagedType0RecordsItemType
    value: str
    purpose: str
    required: bool
    status: EmailMarketingSenderManagedType0RecordsItemStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        purpose = self.purpose

        required = self.required

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
                "purpose": purpose,
                "required": required,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = EmailMarketingSenderManagedType0RecordsItemType(d.pop("type"))

        value = d.pop("value")

        purpose = d.pop("purpose")

        required = d.pop("required")

        _status = d.pop("status", UNSET)
        status: EmailMarketingSenderManagedType0RecordsItemStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = EmailMarketingSenderManagedType0RecordsItemStatus(_status)

        email_marketing_sender_managed_type_0_records_item = cls(
            name=name,
            type_=type_,
            value=value,
            purpose=purpose,
            required=required,
            status=status,
        )

        email_marketing_sender_managed_type_0_records_item.additional_properties = d
        return email_marketing_sender_managed_type_0_records_item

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
