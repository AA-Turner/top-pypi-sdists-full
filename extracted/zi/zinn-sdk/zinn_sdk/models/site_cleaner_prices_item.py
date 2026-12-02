from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_cleaner_prices_item_code import SiteCleanerPricesItemCode

T = TypeVar("T", bound="SiteCleanerPricesItem")


@_attrs_define
class SiteCleanerPricesItem:
    """
    Attributes:
        code (SiteCleanerPricesItemCode):
        amount_minor (int):
        currency (str):
    """

    code: SiteCleanerPricesItemCode
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = SiteCleanerPricesItemCode(d.pop("code"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        site_cleaner_prices_item = cls(
            code=code,
            amount_minor=amount_minor,
            currency=currency,
        )

        return site_cleaner_prices_item
