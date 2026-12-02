from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_lve_state_upgrade_limits_reason import SiteLveStateUpgradeLimitsReason
from ..models.site_lve_state_upgrade_plan_tier import SiteLveStateUpgradePlanTier

if TYPE_CHECKING:
    from ..models.site_lve_state_upgrade_held_type_1 import SiteLveStateUpgradeHeldType1
    from ..models.site_lve_state_upgrade_offers_item import SiteLveStateUpgradeOffersItem


T = TypeVar("T", bound="SiteLveStateUpgrade")


@_attrs_define
class SiteLveStateUpgrade:
    """What the customer can buy for this site (`docs/866` §3). The tier is the PLAN's rung — at least its product line's
    floor (D39: `growth` on every hosting line, `starter` on footprint-free), higher if the plan's price per site earns
    it, or an explicit `lve_tier` grant — raised N rungs by a level-N performance boost. `offers` lists every level that
    would lift THIS site higher than it runs today, and is EMPTY for a static site (served from disk, so no level would
    make it faster; an order for one is refused `boost_adds_nothing`); buying a higher level retires a lower one's
    charge. ⛔ No prices here: the panel reads each level's price from `GET /v1/extras` (`extra_code`) in the customer's
    own currency.

        Attributes:
            limits_reason (SiteLveStateUpgradeLimitsReason): Which rule set this site's CPU and memory (`docs/866` §3):
                `plan` — the plan's rung; `box_floor` — the server it runs on has a higher minimum than the plan's rung;
                `app_size` — an application plan's process size is above the rung, so it is used; `app_size_below_rung` — that
                size is below the rung, and the rung is kept.
            held (None | SiteLveStateUpgradeHeldType1): The boost that sets the site's level today, or `null`.
            boost_level (int): The boost level this site holds (0 for none).
            plan_tier (SiteLveStateUpgradePlanTier): The rung the plan alone gives, before any boost.
            offers (list[SiteLveStateUpgradeOffersItem]):
    """

    limits_reason: SiteLveStateUpgradeLimitsReason
    held: None | SiteLveStateUpgradeHeldType1
    boost_level: int
    plan_tier: SiteLveStateUpgradePlanTier
    offers: list[SiteLveStateUpgradeOffersItem]

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_lve_state_upgrade_held_type_1 import SiteLveStateUpgradeHeldType1  # noqa: PLC0415

        limits_reason = self.limits_reason.value

        held: dict[str, Any] | None
        if isinstance(self.held, SiteLveStateUpgradeHeldType1):
            held = self.held.to_dict()
        else:
            held = self.held

        boost_level = self.boost_level

        plan_tier = self.plan_tier.value

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "limits_reason": limits_reason,
                "held": held,
                "boost_level": boost_level,
                "plan_tier": plan_tier,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_lve_state_upgrade_held_type_1 import SiteLveStateUpgradeHeldType1  # noqa: PLC0415
        from ..models.site_lve_state_upgrade_offers_item import SiteLveStateUpgradeOffersItem  # noqa: PLC0415

        d = dict(src_dict)
        limits_reason = SiteLveStateUpgradeLimitsReason(d.pop("limits_reason"))

        def _parse_held(data: object) -> None | SiteLveStateUpgradeHeldType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                held_type_1 = SiteLveStateUpgradeHeldType1.from_dict(data)

                return held_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteLveStateUpgradeHeldType1, data)

        held = _parse_held(d.pop("held"))

        boost_level = d.pop("boost_level")

        plan_tier = SiteLveStateUpgradePlanTier(d.pop("plan_tier"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SiteLveStateUpgradeOffersItem.from_dict(offers_item_data)

            offers.append(offers_item)

        site_lve_state_upgrade = cls(
            limits_reason=limits_reason,
            held=held,
            boost_level=boost_level,
            plan_tier=plan_tier,
            offers=offers,
        )

        return site_lve_state_upgrade
