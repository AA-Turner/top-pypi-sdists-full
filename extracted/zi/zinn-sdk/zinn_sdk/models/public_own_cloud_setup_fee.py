from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicOwnCloudSetupFee")


@_attrs_define
class PublicOwnCloudSetupFee:
    """
    Attributes:
        location (str): City slug, as in `locations`. Example: falkenstein.
        amount_minor (int):  Example: 5900.
        currency (str):  Example: USD.
    """

    location: str
    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        location = self.location

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "location": location,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        location = d.pop("location")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        public_own_cloud_setup_fee = cls(
            location=location,
            amount_minor=amount_minor,
            currency=currency,
        )

        public_own_cloud_setup_fee.additional_properties = d
        return public_own_cloud_setup_fee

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
