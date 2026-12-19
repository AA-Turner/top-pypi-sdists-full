from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerExtraPriceWrite")


@_attrs_define
class ResellerExtraPriceWrite:
    """
    Attributes:
        extra_code (str):
        currency (str):
        price_minor (int | None): Your price in minor units; null clears it back to our list price.
    """

    extra_code: str
    currency: str
    price_minor: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        extra_code = self.extra_code

        currency = self.currency

        price_minor: int | None
        price_minor = self.price_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "extra_code": extra_code,
                "currency": currency,
                "price_minor": price_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        extra_code = d.pop("extra_code")

        currency = d.pop("currency")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        reseller_extra_price_write = cls(
            extra_code=extra_code,
            currency=currency,
            price_minor=price_minor,
        )

        reseller_extra_price_write.additional_properties = d
        return reseller_extra_price_write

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
