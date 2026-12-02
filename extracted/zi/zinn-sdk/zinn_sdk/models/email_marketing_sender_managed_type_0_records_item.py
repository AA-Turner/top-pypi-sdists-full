from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_managed_type_0_records_item_type import (
    EmailMarketingSenderManagedType0RecordsItemType,
)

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
    """

    name: str
    type_: EmailMarketingSenderManagedType0RecordsItemType
    value: str
    purpose: str
    required: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        purpose = self.purpose

        required = self.required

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = EmailMarketingSenderManagedType0RecordsItemType(d.pop("type"))

        value = d.pop("value")

        purpose = d.pop("purpose")

        required = d.pop("required")

        email_marketing_sender_managed_type_0_records_item = cls(
            name=name,
            type_=type_,
            value=value,
            purpose=purpose,
            required=required,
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
