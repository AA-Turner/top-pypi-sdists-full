from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PbnBoostOffer")


@_attrs_define
class PbnBoostOffer:
    """
    Attributes:
        level (int):
        extra_code (str):
        multiplier_pct (int): CPU and memory as a percentage of the plan's (150 = 1.5x).
        cpu_percent (int): Each PBN site's CPU limit at this level (100 = one core).
        memory_mb (int):
        per_site_minor (int):
        minimum_minor (int):
        price_minor (int): The monthly price for `sites` sites — max(minimum, per site x sites).
        currency (str):
        sites (int):
    """

    level: int
    extra_code: str
    multiplier_pct: int
    cpu_percent: int
    memory_mb: int
    per_site_minor: int
    minimum_minor: int
    price_minor: int
    currency: str
    sites: int

    def to_dict(self) -> dict[str, Any]:
        level = self.level

        extra_code = self.extra_code

        multiplier_pct = self.multiplier_pct

        cpu_percent = self.cpu_percent

        memory_mb = self.memory_mb

        per_site_minor = self.per_site_minor

        minimum_minor = self.minimum_minor

        price_minor = self.price_minor

        currency = self.currency

        sites = self.sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "level": level,
                "extra_code": extra_code,
                "multiplier_pct": multiplier_pct,
                "cpu_percent": cpu_percent,
                "memory_mb": memory_mb,
                "per_site_minor": per_site_minor,
                "minimum_minor": minimum_minor,
                "price_minor": price_minor,
                "currency": currency,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        level = d.pop("level")

        extra_code = d.pop("extra_code")

        multiplier_pct = d.pop("multiplier_pct")

        cpu_percent = d.pop("cpu_percent")

        memory_mb = d.pop("memory_mb")

        per_site_minor = d.pop("per_site_minor")

        minimum_minor = d.pop("minimum_minor")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        sites = d.pop("sites")

        pbn_boost_offer = cls(
            level=level,
            extra_code=extra_code,
            multiplier_pct=multiplier_pct,
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            per_site_minor=per_site_minor,
            minimum_minor=minimum_minor,
            price_minor=price_minor,
            currency=currency,
            sites=sites,
        )

        return pbn_boost_offer
