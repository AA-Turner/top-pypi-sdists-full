from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_dns_change_action import EmailMarketingSenderDnsChangeAction
from ..models.email_marketing_sender_dns_change_type import EmailMarketingSenderDnsChangeType
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingSenderDnsChange")


@_attrs_define
class EmailMarketingSenderDnsChange:
    """
    Attributes:
        name (str): The fully qualified record name.
        type_ (EmailMarketingSenderDnsChangeType):
        action (EmailMarketingSenderDnsChangeAction):
        value (str):
        current (list[str]): What a `replace` overwrites.
        priority (int | Unset): MX records only.
    """

    name: str
    type_: EmailMarketingSenderDnsChangeType
    action: EmailMarketingSenderDnsChangeAction
    value: str
    current: list[str]
    priority: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        type_ = self.type_.value

        action = self.action.value

        value = self.value

        current = self.current

        priority = self.priority

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "type": type_,
                "action": action,
                "value": value,
                "current": current,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        type_ = EmailMarketingSenderDnsChangeType(d.pop("type"))

        action = EmailMarketingSenderDnsChangeAction(d.pop("action"))

        value = d.pop("value")

        current = cast(list[str], d.pop("current"))

        priority = d.pop("priority", UNSET)

        email_marketing_sender_dns_change = cls(
            name=name,
            type_=type_,
            action=action,
            value=value,
            current=current,
            priority=priority,
        )

        email_marketing_sender_dns_change.additional_properties = d
        return email_marketing_sender_dns_change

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
