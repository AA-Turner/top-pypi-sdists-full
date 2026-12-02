from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerAiPriceWrite")


@_attrs_define
class ResellerAiPriceWrite:
    """
    Attributes:
        pack_code (str):
        price_minor (int | None): What your client pays, integer minor units. **`null` resets this pack to Zinn®'s
            price** and removes your override. A zero or negative value is refused.
        currency (str | Unset):
        is_active (bool | Unset):
    """

    pack_code: str
    price_minor: int | None
    currency: str | Unset = UNSET
    is_active: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        pack_code = self.pack_code

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        is_active = self.is_active

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pack_code": pack_code,
                "price_minor": price_minor,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if is_active is not UNSET:
            field_dict["is_active"] = is_active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pack_code = d.pop("pack_code")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency", UNSET)

        is_active = d.pop("is_active", UNSET)

        reseller_ai_price_write = cls(
            pack_code=pack_code,
            price_minor=price_minor,
            currency=currency,
            is_active=is_active,
        )

        return reseller_ai_price_write
