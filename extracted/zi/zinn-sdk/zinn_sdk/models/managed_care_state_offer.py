from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ManagedCareStateOffer")


@_attrs_define
class ManagedCareStateOffer:
    """
    Attributes:
        code (str):
        price_minor (int | None): Live price in minor units; null when not sold in this currency.
        currency (str):
        orderable (bool):
    """

    code: str
    price_minor: int | None
    currency: str
    orderable: bool

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        price_minor: int | None
        price_minor = self.price_minor

        currency = self.currency

        orderable = self.orderable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "price_minor": price_minor,
                "currency": currency,
                "orderable": orderable,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        def _parse_price_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_minor = _parse_price_minor(d.pop("price_minor"))

        currency = d.pop("currency")

        orderable = d.pop("orderable")

        managed_care_state_offer = cls(
            code=code,
            price_minor=price_minor,
            currency=currency,
            orderable=orderable,
        )

        return managed_care_state_offer
