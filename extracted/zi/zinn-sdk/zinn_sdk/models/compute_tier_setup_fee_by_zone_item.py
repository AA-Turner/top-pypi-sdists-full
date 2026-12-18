from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTierSetupFeeByZoneItem")


@_attrs_define
class ComputeTierSetupFeeByZoneItem:
    """
    Attributes:
        zone (str): The data centre, as in `zone_prices`.
        amount_minor (int): The fee, minor units.
        currency (str): ISO 4217 code of `amount_minor`.
    """

    zone: str
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "zone": zone,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_tier_setup_fee_by_zone_item = cls(
            zone=zone,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_tier_setup_fee_by_zone_item
