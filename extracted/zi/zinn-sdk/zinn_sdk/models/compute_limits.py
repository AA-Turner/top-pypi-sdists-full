from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeLimits")


@_attrs_define
class ComputeLimits:
    """What one account may run at once on our cloud.

    Attributes:
        max_servers (int):
        max_vcpus (int):
        max_monthly_spend_minor (int): Committed monthly spend across every machine, in `currency` minor units.
        currency (str): ISO-4217.
    """

    max_servers: int
    max_vcpus: int
    max_monthly_spend_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        max_servers = self.max_servers

        max_vcpus = self.max_vcpus

        max_monthly_spend_minor = self.max_monthly_spend_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "max_servers": max_servers,
                "max_vcpus": max_vcpus,
                "max_monthly_spend_minor": max_monthly_spend_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        max_servers = d.pop("max_servers")

        max_vcpus = d.pop("max_vcpus")

        max_monthly_spend_minor = d.pop("max_monthly_spend_minor")

        currency = d.pop("currency")

        compute_limits = cls(
            max_servers=max_servers,
            max_vcpus=max_vcpus,
            max_monthly_spend_minor=max_monthly_spend_minor,
            currency=currency,
        )

        return compute_limits
