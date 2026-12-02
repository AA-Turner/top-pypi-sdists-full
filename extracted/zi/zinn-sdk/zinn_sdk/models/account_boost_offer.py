from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.account_boost_site_counts import AccountBoostSiteCounts


T = TypeVar("T", bound="AccountBoostOffer")


@_attrs_define
class AccountBoostOffer:
    """
    Attributes:
        level (int):
        extra_code (str):
        multiplier_pct (int): CPU and memory as a percentage of the plan's rung.
        cpu_percent (int): On a site at the growth floor (the usual plan rung).
        memory_mb (int):
        per_site_standard_minor (int):
        per_site_heavy_minor (int):
        minimum_minor (int):
        price_minor (int): What this account would pay a month today.
        currency (str):
        sites (AccountBoostSiteCounts):
    """

    level: int
    extra_code: str
    multiplier_pct: int
    cpu_percent: int
    memory_mb: int
    per_site_standard_minor: int
    per_site_heavy_minor: int
    minimum_minor: int
    price_minor: int
    currency: str
    sites: AccountBoostSiteCounts

    def to_dict(self) -> dict[str, Any]:
        level = self.level

        extra_code = self.extra_code

        multiplier_pct = self.multiplier_pct

        cpu_percent = self.cpu_percent

        memory_mb = self.memory_mb

        per_site_standard_minor = self.per_site_standard_minor

        per_site_heavy_minor = self.per_site_heavy_minor

        minimum_minor = self.minimum_minor

        price_minor = self.price_minor

        currency = self.currency

        sites = self.sites.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "level": level,
                "extra_code": extra_code,
                "multiplier_pct": multiplier_pct,
                "cpu_percent": cpu_percent,
                "memory_mb": memory_mb,
                "per_site_standard_minor": per_site_standard_minor,
                "per_site_heavy_minor": per_site_heavy_minor,
                "minimum_minor": minimum_minor,
                "price_minor": price_minor,
                "currency": currency,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_boost_site_counts import AccountBoostSiteCounts  # noqa: PLC0415

        d = dict(src_dict)
        level = d.pop("level")

        extra_code = d.pop("extra_code")

        multiplier_pct = d.pop("multiplier_pct")

        cpu_percent = d.pop("cpu_percent")

        memory_mb = d.pop("memory_mb")

        per_site_standard_minor = d.pop("per_site_standard_minor")

        per_site_heavy_minor = d.pop("per_site_heavy_minor")

        minimum_minor = d.pop("minimum_minor")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        sites = AccountBoostSiteCounts.from_dict(d.pop("sites"))

        account_boost_offer = cls(
            level=level,
            extra_code=extra_code,
            multiplier_pct=multiplier_pct,
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            per_site_standard_minor=per_site_standard_minor,
            per_site_heavy_minor=per_site_heavy_minor,
            minimum_minor=minimum_minor,
            price_minor=price_minor,
            currency=currency,
            sites=sites,
        )

        return account_boost_offer
