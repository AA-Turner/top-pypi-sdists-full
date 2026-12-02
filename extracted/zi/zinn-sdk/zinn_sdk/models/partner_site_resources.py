from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.partner_site_resources_limits_reason import PartnerSiteResourcesLimitsReason

if TYPE_CHECKING:
    from ..models.partner_site_resources_held_type_1 import PartnerSiteResourcesHeldType1
    from ..models.partner_site_resources_limits import PartnerSiteResourcesLimits
    from ..models.partner_site_resources_offers_item import PartnerSiteResourcesOffersItem
    from ..models.partner_site_resources_usage_24h_type_1 import PartnerSiteResourcesUsage24HType1


T = TypeVar("T", bound="PartnerSiteResources")


@_attrs_define
class PartnerSiteResources:
    """
    Attributes:
        site_id (UUID):
        plan_tier (str):
        limits_reason (PartnerSiteResourcesLimitsReason): Which rule set this site's CPU and memory (`docs/866` §3):
            `plan` — the plan's rung; `box_floor` — the server it runs on has a higher minimum than the plan's rung;
            `app_size` — an application plan's process size is above the rung, so it is used; `app_size_below_rung` — that
            size is below the rung, and the rung is kept.
        tier (str):
        boost_level (int):
        limits (PartnerSiteResourcesLimits):
        usage_24h (None | PartnerSiteResourcesUsage24HType1):
        held (None | PartnerSiteResourcesHeldType1):
        offers (list[PartnerSiteResourcesOffersItem]):
    """

    site_id: UUID
    plan_tier: str
    limits_reason: PartnerSiteResourcesLimitsReason
    tier: str
    boost_level: int
    limits: PartnerSiteResourcesLimits
    usage_24h: None | PartnerSiteResourcesUsage24HType1
    held: None | PartnerSiteResourcesHeldType1
    offers: list[PartnerSiteResourcesOffersItem]

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_site_resources_held_type_1 import PartnerSiteResourcesHeldType1  # noqa: PLC0415
        from ..models.partner_site_resources_usage_24h_type_1 import PartnerSiteResourcesUsage24HType1  # noqa: PLC0415

        site_id = str(self.site_id)

        plan_tier = self.plan_tier

        limits_reason = self.limits_reason.value

        tier = self.tier

        boost_level = self.boost_level

        limits = self.limits.to_dict()

        usage_24h: dict[str, Any] | None
        if isinstance(self.usage_24h, PartnerSiteResourcesUsage24HType1):
            usage_24h = self.usage_24h.to_dict()
        else:
            usage_24h = self.usage_24h

        held: dict[str, Any] | None
        if isinstance(self.held, PartnerSiteResourcesHeldType1):
            held = self.held.to_dict()
        else:
            held = self.held

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "plan_tier": plan_tier,
                "limits_reason": limits_reason,
                "tier": tier,
                "boost_level": boost_level,
                "limits": limits,
                "usage_24h": usage_24h,
                "held": held,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_resources_held_type_1 import PartnerSiteResourcesHeldType1  # noqa: PLC0415
        from ..models.partner_site_resources_limits import PartnerSiteResourcesLimits  # noqa: PLC0415
        from ..models.partner_site_resources_offers_item import PartnerSiteResourcesOffersItem  # noqa: PLC0415
        from ..models.partner_site_resources_usage_24h_type_1 import PartnerSiteResourcesUsage24HType1  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        plan_tier = d.pop("plan_tier")

        limits_reason = PartnerSiteResourcesLimitsReason(d.pop("limits_reason"))

        tier = d.pop("tier")

        boost_level = d.pop("boost_level")

        limits = PartnerSiteResourcesLimits.from_dict(d.pop("limits"))

        def _parse_usage_24h(data: object) -> None | PartnerSiteResourcesUsage24HType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                usage_24h_type_1 = PartnerSiteResourcesUsage24HType1.from_dict(data)

                return usage_24h_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSiteResourcesUsage24HType1, data)

        usage_24h = _parse_usage_24h(d.pop("usage_24h"))

        def _parse_held(data: object) -> None | PartnerSiteResourcesHeldType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                held_type_1 = PartnerSiteResourcesHeldType1.from_dict(data)

                return held_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSiteResourcesHeldType1, data)

        held = _parse_held(d.pop("held"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = PartnerSiteResourcesOffersItem.from_dict(offers_item_data)

            offers.append(offers_item)

        partner_site_resources = cls(
            site_id=site_id,
            plan_tier=plan_tier,
            limits_reason=limits_reason,
            tier=tier,
            boost_level=boost_level,
            limits=limits,
            usage_24h=usage_24h,
            held=held,
            offers=offers,
        )

        return partner_site_resources
