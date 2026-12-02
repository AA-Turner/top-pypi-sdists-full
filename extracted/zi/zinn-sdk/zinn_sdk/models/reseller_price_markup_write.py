from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerPriceMarkupWrite")


@_attrs_define
class ResellerPriceMarkupWrite:
    """
    Attributes:
        plan_ids (list[UUID]):
        interval (str):
        currency (str):
        markup_bps (int): Basis points over our list price (1000 = 10%), floored like the default markup.
    """

    plan_ids: list[UUID]
    interval: str
    currency: str
    markup_bps: int

    def to_dict(self) -> dict[str, Any]:
        plan_ids = []
        for plan_ids_item_data in self.plan_ids:
            plan_ids_item = str(plan_ids_item_data)
            plan_ids.append(plan_ids_item)

        interval = self.interval

        currency = self.currency

        markup_bps = self.markup_bps

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_ids": plan_ids,
                "interval": interval,
                "currency": currency,
                "markup_bps": markup_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_ids = []
        _plan_ids = d.pop("plan_ids")
        for plan_ids_item_data in _plan_ids:
            plan_ids_item = UUID(plan_ids_item_data)

            plan_ids.append(plan_ids_item)

        interval = d.pop("interval")

        currency = d.pop("currency")

        markup_bps = d.pop("markup_bps")

        reseller_price_markup_write = cls(
            plan_ids=plan_ids,
            interval=interval,
            currency=currency,
            markup_bps=markup_bps,
        )

        return reseller_price_markup_write
