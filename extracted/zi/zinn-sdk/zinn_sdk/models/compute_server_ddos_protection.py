from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerDdosProtection")


@_attrs_define
class ComputeServerDdosProtection:
    """
    Attributes:
        available (bool):
        enabled (bool):
        price_minor (int | None): Monthly price while on, minor units of currency; null when not offered.
        currency (str):
    """

    available: bool
    enabled: bool
    price_minor: int | None
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        enabled = self.enabled

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "enabled": enabled,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        enabled = d.pop("enabled")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency")

        compute_server_ddos_protection = cls(
            available=available,
            enabled=enabled,
            price_minor=price_minor,
            currency=currency,
        )

        compute_server_ddos_protection.additional_properties = d
        return compute_server_ddos_protection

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
