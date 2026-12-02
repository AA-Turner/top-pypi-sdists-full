from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CommissionSample")


@_attrs_define
class CommissionSample:
    """A worked $100.00 split, so an operator can check the rate by hand. ⛔ A sample, not a real order and not a price we
    charge.

        Attributes:
            currency (str):  Example: USD.
            sale_minor (int):  Example: 10000.
            commission_minor (int):  Example: 1500.
            vendor_net_minor (int):  Example: 8500.
    """

    currency: str
    sale_minor: int
    commission_minor: int
    vendor_net_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        sale_minor = self.sale_minor

        commission_minor = self.commission_minor

        vendor_net_minor = self.vendor_net_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "sale_minor": sale_minor,
                "commission_minor": commission_minor,
                "vendor_net_minor": vendor_net_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        sale_minor = d.pop("sale_minor")

        commission_minor = d.pop("commission_minor")

        vendor_net_minor = d.pop("vendor_net_minor")

        commission_sample = cls(
            currency=currency,
            sale_minor=sale_minor,
            commission_minor=commission_minor,
            vendor_net_minor=vendor_net_minor,
        )

        commission_sample.additional_properties = d
        return commission_sample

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
