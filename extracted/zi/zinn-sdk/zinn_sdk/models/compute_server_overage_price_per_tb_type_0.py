from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerOveragePricePerTbType0")


@_attrs_define
class ComputeServerOveragePricePerTbType0:
    """⚖️ Owner decision D73: what one TB beyond the included traffic costs THIS customer (their price, never our cost),
    for a machine on our own cloud — the rate the period is pinned to once metering has started, else the one it would
    be priced at. `null` for a machine on another range, or one whose location the ladder does not price (the meter
    counts that and charges nothing).

        Attributes:
            amount_minor (int):
            currency (str):
    """

    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_server_overage_price_per_tb_type_0 = cls(
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_server_overage_price_per_tb_type_0
