from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsCallNumberOffer")


@_attrs_define
class AdsCallNumberOffer:
    """
    Attributes:
        phone_number (str):
        locality (str):
        first_month_usd_micros (int): What buying it costs now — the vendor's upfront fee plus the first month, with the
            margin.
        monthly_usd_micros (int):
    """

    phone_number: str
    locality: str
    first_month_usd_micros: int
    monthly_usd_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone_number = self.phone_number

        locality = self.locality

        first_month_usd_micros = self.first_month_usd_micros

        monthly_usd_micros = self.monthly_usd_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone_number": phone_number,
                "locality": locality,
                "first_month_usd_micros": first_month_usd_micros,
                "monthly_usd_micros": monthly_usd_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phone_number = d.pop("phone_number")

        locality = d.pop("locality")

        first_month_usd_micros = d.pop("first_month_usd_micros")

        monthly_usd_micros = d.pop("monthly_usd_micros")

        ads_call_number_offer = cls(
            phone_number=phone_number,
            locality=locality,
            first_month_usd_micros=first_month_usd_micros,
            monthly_usd_micros=monthly_usd_micros,
        )

        ads_call_number_offer.additional_properties = d
        return ads_call_number_offer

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
