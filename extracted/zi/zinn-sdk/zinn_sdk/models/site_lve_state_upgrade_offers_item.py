from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_lve_state_upgrade_offers_item_tier import SiteLveStateUpgradeOffersItemTier

T = TypeVar("T", bound="SiteLveStateUpgradeOffersItem")


@_attrs_define
class SiteLveStateUpgradeOffersItem:
    """
    Attributes:
        extra_code (str): The extras code to buy — `POST /v1/extras/{code}/purchase` with this site's id.
        level (int):
        tier (SiteLveStateUpgradeOffersItemTier):
        tier_label_key (str):
        speed (int): CPU the site would get, percent of one core.
        pmem_mb (int):
        ep (int):
    """

    extra_code: str
    level: int
    tier: SiteLveStateUpgradeOffersItemTier
    tier_label_key: str
    speed: int
    pmem_mb: int
    ep: int

    def to_dict(self) -> dict[str, Any]:
        extra_code = self.extra_code

        level = self.level

        tier = self.tier.value

        tier_label_key = self.tier_label_key

        speed = self.speed

        pmem_mb = self.pmem_mb

        ep = self.ep

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "extra_code": extra_code,
                "level": level,
                "tier": tier,
                "tier_label_key": tier_label_key,
                "speed": speed,
                "pmem_mb": pmem_mb,
                "ep": ep,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        extra_code = d.pop("extra_code")

        level = d.pop("level")

        tier = SiteLveStateUpgradeOffersItemTier(d.pop("tier"))

        tier_label_key = d.pop("tier_label_key")

        speed = d.pop("speed")

        pmem_mb = d.pop("pmem_mb")

        ep = d.pop("ep")

        site_lve_state_upgrade_offers_item = cls(
            extra_code=extra_code,
            level=level,
            tier=tier,
            tier_label_key=tier_label_key,
            speed=speed,
            pmem_mb=pmem_mb,
            ep=ep,
        )

        return site_lve_state_upgrade_offers_item
