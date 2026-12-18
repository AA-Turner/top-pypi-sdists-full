from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTrafficPackQuote")


@_attrs_define
class ComputeTrafficPackQuote:
    """
    Attributes:
        tb (int):
        unit_price_minor (int): Price of one TB in minor units.
        net_minor (int): unit_price_minor x tb, before tax.
        currency (str):
        period (str): The month the pack counts in (YYYY-MM).
        expires_at (datetime.datetime): When the pack expires (the reset); never pro-rated.
        days_left (int): Whole days the pack will last, rounded up.
        expiry_note (str):
    """

    tb: int
    unit_price_minor: int
    net_minor: int
    currency: str
    period: str
    expires_at: datetime.datetime
    days_left: int
    expiry_note: str

    def to_dict(self) -> dict[str, Any]:
        tb = self.tb

        unit_price_minor = self.unit_price_minor

        net_minor = self.net_minor

        currency = self.currency

        period = self.period

        expires_at = self.expires_at.isoformat()

        days_left = self.days_left

        expiry_note = self.expiry_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tb": tb,
                "unit_price_minor": unit_price_minor,
                "net_minor": net_minor,
                "currency": currency,
                "period": period,
                "expires_at": expires_at,
                "days_left": days_left,
                "expiry_note": expiry_note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tb = d.pop("tb")

        unit_price_minor = d.pop("unit_price_minor")

        net_minor = d.pop("net_minor")

        currency = d.pop("currency")

        period = d.pop("period")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        days_left = d.pop("days_left")

        expiry_note = d.pop("expiry_note")

        compute_traffic_pack_quote = cls(
            tb=tb,
            unit_price_minor=unit_price_minor,
            net_minor=net_minor,
            currency=currency,
            period=period,
            expires_at=expires_at,
            days_left=days_left,
            expiry_note=expiry_note,
        )

        return compute_traffic_pack_quote
