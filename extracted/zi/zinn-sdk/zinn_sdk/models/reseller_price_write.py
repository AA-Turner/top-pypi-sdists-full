from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerPriceWrite")


@_attrs_define
class ResellerPriceWrite:
    """
    Attributes:
        plan_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        interval (str):
        currency (str):
        amount_minor (int):
        is_active (bool | Unset):
        confirm_below_cost (bool | Unset): Save a price below your wholesale cost (false when omitted). Only read when
            the price is below cost; without it such a price is refused with `refusal.reseller.belowCostConfirm`.
    """

    plan_id: UUID
    interval: str
    currency: str
    amount_minor: int
    is_active: bool | Unset = UNSET
    confirm_below_cost: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plan_id = str(self.plan_id)

        interval = self.interval

        currency = self.currency

        amount_minor = self.amount_minor

        is_active = self.is_active

        confirm_below_cost = self.confirm_below_cost

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_id": plan_id,
                "interval": interval,
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )
        if is_active is not UNSET:
            field_dict["is_active"] = is_active
        if confirm_below_cost is not UNSET:
            field_dict["confirm_below_cost"] = confirm_below_cost

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_id = UUID(d.pop("plan_id"))

        interval = d.pop("interval")

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        is_active = d.pop("is_active", UNSET)

        confirm_below_cost = d.pop("confirm_below_cost", UNSET)

        reseller_price_write = cls(
            plan_id=plan_id,
            interval=interval,
            currency=currency,
            amount_minor=amount_minor,
            is_active=is_active,
            confirm_below_cost=confirm_below_cost,
        )

        return reseller_price_write
