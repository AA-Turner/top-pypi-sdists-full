from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OrderAdsCallNumberBody")


@_attrs_define
class OrderAdsCallNumberBody:
    """
    Attributes:
        phone_number (str): E.164, from the search.
        forward_to (str): The customer's own US number, E.164.
        name (str | Unset):
        first_month_usd_micros (int | Unset): The first-month price the customer was shown by `searchAdsCallNumbers`
            (USD micros). A different price now is refused (`callPriceChanged`), never charged.
    """

    phone_number: str
    forward_to: str
    name: str | Unset = UNSET
    first_month_usd_micros: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone_number = self.phone_number

        forward_to = self.forward_to

        name = self.name

        first_month_usd_micros = self.first_month_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone_number": phone_number,
                "forward_to": forward_to,
            }
        )
        if name is not UNSET:
            field_dict["name"] = name
        if first_month_usd_micros is not UNSET:
            field_dict["first_month_usd_micros"] = first_month_usd_micros

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phone_number = d.pop("phone_number")

        forward_to = d.pop("forward_to")

        name = d.pop("name", UNSET)

        first_month_usd_micros = d.pop("first_month_usd_micros", UNSET)

        order_ads_call_number_body = cls(
            phone_number=phone_number,
            forward_to=forward_to,
            name=name,
            first_month_usd_micros=first_month_usd_micros,
        )

        order_ads_call_number_body.additional_properties = d
        return order_ads_call_number_body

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
