from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetExtraVendorCostBody")


@_attrs_define
class SetExtraVendorCostBody:
    """
    Attributes:
        vendor_cost_minor (int | None): What the supplier bills us for one period, in integer minor units (§2.8). `null`
            clears it. A recorded **zero** is a real and different answer — "we checked, it costs us nothing" — and keeps
            the grace ladder.
        reason (str): Where the figure comes from — an invoice or a contract. Required: a row that decides whether a
            paying customer's add-on stops on their first declined card must be traceable to something checkable.
        vendor_cost_currency (str | Unset): The supplier's ISO currency, which is frequently not the one the customer
            pays in. Required with an amount; refused beside a `null`.
    """

    vendor_cost_minor: int | None
    reason: str
    vendor_cost_currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor_cost_minor: int | None
        vendor_cost_minor = self.vendor_cost_minor

        reason = self.reason

        vendor_cost_currency = self.vendor_cost_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor_cost_minor": vendor_cost_minor,
                "reason": reason,
            }
        )
        if vendor_cost_currency is not UNSET:
            field_dict["vendor_cost_currency"] = vendor_cost_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_vendor_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vendor_cost_minor = _parse_vendor_cost_minor(d.pop("vendor_cost_minor"))

        reason = d.pop("reason")

        vendor_cost_currency = d.pop("vendor_cost_currency", UNSET)

        set_extra_vendor_cost_body = cls(
            vendor_cost_minor=vendor_cost_minor,
            reason=reason,
            vendor_cost_currency=vendor_cost_currency,
        )

        set_extra_vendor_cost_body.additional_properties = d
        return set_extra_vendor_cost_body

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
