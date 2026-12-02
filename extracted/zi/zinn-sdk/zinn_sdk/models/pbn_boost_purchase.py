from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="PbnBoostPurchase")


@_attrs_define
class PbnBoostPurchase:
    """
    Attributes:
        purchase_id (UUID):
        level (int):
        extra_code (str):
        status (str):
        amount_minor (int):
        currency (str):
    """

    purchase_id: UUID
    level: int
    extra_code: str
    status: str
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        level = self.level

        extra_code = self.extra_code

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "level": level,
                "extra_code": extra_code,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        level = d.pop("level")

        extra_code = d.pop("extra_code")

        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        pbn_boost_purchase = cls(
            purchase_id=purchase_id,
            level=level,
            extra_code=extra_code,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
        )

        return pbn_boost_purchase
