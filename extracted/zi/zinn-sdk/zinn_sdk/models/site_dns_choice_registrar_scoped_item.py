from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_dns_choice_registrar_scoped_item_reason import SiteDnsChoiceRegistrarScopedItemReason

T = TypeVar("T", bound="SiteDnsChoiceRegistrarScopedItem")


@_attrs_define
class SiteDnsChoiceRegistrarScopedItem:
    """
    Attributes:
        vendor (str):  Example: namecheap_dns.
        reason (SiteDnsChoiceRegistrarScopedItemReason):
    """

    vendor: str
    reason: SiteDnsChoiceRegistrarScopedItemReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor = d.pop("vendor")

        reason = SiteDnsChoiceRegistrarScopedItemReason(d.pop("reason"))

        site_dns_choice_registrar_scoped_item = cls(
            vendor=vendor,
            reason=reason,
        )

        site_dns_choice_registrar_scoped_item.additional_properties = d
        return site_dns_choice_registrar_scoped_item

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
