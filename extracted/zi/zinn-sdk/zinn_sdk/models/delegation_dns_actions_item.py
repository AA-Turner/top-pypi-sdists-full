from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.delegation_dns_actions_item_reason import DelegationDnsActionsItemReason
from ..models.delegation_dns_actions_item_type import DelegationDnsActionsItemType

T = TypeVar("T", bound="DelegationDnsActionsItem")


@_attrs_define
class DelegationDnsActionsItem:
    """
    Attributes:
        type_ (DelegationDnsActionsItemType):
        name (str): The full hostname to add.
        value (str): What the record points to.
        reason (DelegationDnsActionsItemReason):
    """

    type_: DelegationDnsActionsItemType
    name: str
    value: str
    reason: DelegationDnsActionsItemReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        name = self.name

        value = self.value

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
                "value": value,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = DelegationDnsActionsItemType(d.pop("type"))

        name = d.pop("name")

        value = d.pop("value")

        reason = DelegationDnsActionsItemReason(d.pop("reason"))

        delegation_dns_actions_item = cls(
            type_=type_,
            name=name,
            value=value,
            reason=reason,
        )

        delegation_dns_actions_item.additional_properties = d
        return delegation_dns_actions_item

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
