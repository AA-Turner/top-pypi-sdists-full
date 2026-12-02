from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerCapabilitiesHostingOrdersTermDiscountBps")


@_attrs_define
class PartnerCapabilitiesHostingOrdersTermDiscountBps:
    """Basis points off the TOTAL, by term in months, e.g. 3 -> 500. The 12-month entry (1666) is derived: owner D28
    (2026-10-06) sells every year at exactly ten months, and the charge is monthly x 10, never this rate applied.

    """

    additional_properties: dict[str, int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        partner_capabilities_hosting_orders_term_discount_bps = cls()

        partner_capabilities_hosting_orders_term_discount_bps.additional_properties = d
        return partner_capabilities_hosting_orders_term_discount_bps

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
