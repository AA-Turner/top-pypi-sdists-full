from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputePanelLswsTier")


@_attrs_define
class ComputePanelLswsTier:
    """One LiteSpeed Enterprise vCPU tier on a Zinn® panel server.

    Attributes:
        tier (str):
        name (str):
        min_vcpu (int):
        max_vcpu (int | None): The largest size in this tier; null = no upper bound.
        amount_minor (int): Monthly price in integer minor units of `currency`.
        currency (str):
    """

    tier: str
    name: str
    min_vcpu: int
    max_vcpu: int | None
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        name = self.name

        min_vcpu = self.min_vcpu

        max_vcpu: int | None
        max_vcpu = self.max_vcpu

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
                "name": name,
                "min_vcpu": min_vcpu,
                "max_vcpu": max_vcpu,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        name = d.pop("name")

        min_vcpu = d.pop("min_vcpu")

        def _parse_max_vcpu(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_vcpu = _parse_max_vcpu(d.pop("max_vcpu"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_panel_lsws_tier = cls(
            tier=tier,
            name=name,
            min_vcpu=min_vcpu,
            max_vcpu=max_vcpu,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_panel_lsws_tier
