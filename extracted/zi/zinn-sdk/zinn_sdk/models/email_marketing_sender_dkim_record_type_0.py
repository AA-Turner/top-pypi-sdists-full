from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_dkim_record_type_0_type import EmailMarketingSenderDkimRecordType0Type

T = TypeVar("T", bound="EmailMarketingSenderDkimRecordType0")


@_attrs_define
class EmailMarketingSenderDkimRecordType0:
    """Pool senders only (kind pool, docs/1052 §10b): the TXT record the From domain publishes so Zinn® sending can DKIM-
    sign as that domain. The selector is per organisation. Null for your own SMTP, or when the key could not be read.

        Attributes:
            name (str):
            type_ (EmailMarketingSenderDkimRecordType0Type):
            value (str):
    """

    name: str
    type_: EmailMarketingSenderDkimRecordType0Type
    value: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = EmailMarketingSenderDkimRecordType0Type(d.pop("type"))

        value = d.pop("value")

        email_marketing_sender_dkim_record_type_0 = cls(
            name=name,
            type_=type_,
            value=value,
        )

        email_marketing_sender_dkim_record_type_0.additional_properties = d
        return email_marketing_sender_dkim_record_type_0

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
