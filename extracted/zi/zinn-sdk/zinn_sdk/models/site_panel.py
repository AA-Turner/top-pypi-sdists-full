from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connector_brand import ConnectorBrand
    from ..models.site_panel_allowance import SitePanelAllowance
    from ..models.site_panel_card import SitePanelCard
    from ..models.site_panel_link import SitePanelLink
    from ..models.site_panel_plan import SitePanelPlan
    from ..models.site_panel_zinn_ads_type_1 import SitePanelZinnAdsType1


T = TypeVar("T", bound="SitePanel")


@_attrs_define
class SitePanel:
    """Everything the must-use plugin renders on one site's dashboard.

    Attributes:
        plan (SitePanelPlan): The governing subscription's name and renewal date. ⛔ **Empty when nothing governs this
            site** — a staff-assigned or trial site — rather than a fabricated "Free" plan, which would put a word on a
            customer's dashboard that appears on no invoice they have received.
        allowances (list[SitePanelAllowance]):
        plan_links (list[SitePanelLink]):
        cards (list[SitePanelCard]):
        admin_bar (list[SitePanelLink]):
        ttl (int): How long the plugin may serve this answer before asking again, in seconds. Sent rather than hard-
            coded in the plugin, so the refresh cadence can change on the estate without a release.
        zinn_ads (None | SitePanelZinnAdsType1 | Unset): The Zinn® Ads dashboard notice (za-35), or `null` where it must
            not show. ⛔⛔ Always `null` on a Footprint-Free (PBN) site and on a site with no product line — the plugin shows
            the notice only when this carries a URL, so the footprint rule is decided here, fail-closed, from the site's own
            product line. `url` is the public Zinn® Ads page in the requested locale (its translated slug once settled).
        white_label (ConnectorBrand | Unset): Which face the Zinn® Connector plugin wears on a paired site (ANS-209 /
            P7-229). `white_label` is true only when the site's organisation is a CLIENT of a white-label reseller: the
            plugin then shows `name` (or neutral wording when it is empty) and never our name, links or adverts. The
            reseller itself, a client of an unbranded reseller and a direct customer all get `white_label: false` and the
            plugin's own copy.
    """

    plan: SitePanelPlan
    allowances: list[SitePanelAllowance]
    plan_links: list[SitePanelLink]
    cards: list[SitePanelCard]
    admin_bar: list[SitePanelLink]
    ttl: int
    zinn_ads: None | SitePanelZinnAdsType1 | Unset = UNSET
    white_label: ConnectorBrand | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_panel_zinn_ads_type_1 import SitePanelZinnAdsType1  # noqa: PLC0415

        plan = self.plan.to_dict()

        allowances = []
        for allowances_item_data in self.allowances:
            allowances_item = allowances_item_data.to_dict()
            allowances.append(allowances_item)

        plan_links = []
        for plan_links_item_data in self.plan_links:
            plan_links_item = plan_links_item_data.to_dict()
            plan_links.append(plan_links_item)

        cards = []
        for cards_item_data in self.cards:
            cards_item = cards_item_data.to_dict()
            cards.append(cards_item)

        admin_bar = []
        for admin_bar_item_data in self.admin_bar:
            admin_bar_item = admin_bar_item_data.to_dict()
            admin_bar.append(admin_bar_item)

        ttl = self.ttl

        zinn_ads: dict[str, Any] | None | Unset
        if isinstance(self.zinn_ads, Unset):
            zinn_ads = UNSET
        elif isinstance(self.zinn_ads, SitePanelZinnAdsType1):
            zinn_ads = self.zinn_ads.to_dict()
        else:
            zinn_ads = self.zinn_ads

        white_label: dict[str, Any] | Unset = UNSET
        if not isinstance(self.white_label, Unset):
            white_label = self.white_label.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan": plan,
                "allowances": allowances,
                "plan_links": plan_links,
                "cards": cards,
                "admin_bar": admin_bar,
                "ttl": ttl,
            }
        )
        if zinn_ads is not UNSET:
            field_dict["zinn_ads"] = zinn_ads
        if white_label is not UNSET:
            field_dict["white_label"] = white_label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connector_brand import ConnectorBrand  # noqa: PLC0415
        from ..models.site_panel_allowance import SitePanelAllowance  # noqa: PLC0415
        from ..models.site_panel_card import SitePanelCard  # noqa: PLC0415
        from ..models.site_panel_link import SitePanelLink  # noqa: PLC0415
        from ..models.site_panel_plan import SitePanelPlan  # noqa: PLC0415
        from ..models.site_panel_zinn_ads_type_1 import SitePanelZinnAdsType1  # noqa: PLC0415

        d = dict(src_dict)
        plan = SitePanelPlan.from_dict(d.pop("plan"))

        allowances = []
        _allowances = d.pop("allowances")
        for allowances_item_data in _allowances:
            allowances_item = SitePanelAllowance.from_dict(allowances_item_data)

            allowances.append(allowances_item)

        plan_links = []
        _plan_links = d.pop("plan_links")
        for plan_links_item_data in _plan_links:
            plan_links_item = SitePanelLink.from_dict(plan_links_item_data)

            plan_links.append(plan_links_item)

        cards = []
        _cards = d.pop("cards")
        for cards_item_data in _cards:
            cards_item = SitePanelCard.from_dict(cards_item_data)

            cards.append(cards_item)

        admin_bar = []
        _admin_bar = d.pop("admin_bar")
        for admin_bar_item_data in _admin_bar:
            admin_bar_item = SitePanelLink.from_dict(admin_bar_item_data)

            admin_bar.append(admin_bar_item)

        ttl = d.pop("ttl")

        def _parse_zinn_ads(data: object) -> None | SitePanelZinnAdsType1 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                zinn_ads_type_1 = SitePanelZinnAdsType1.from_dict(data)

                return zinn_ads_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SitePanelZinnAdsType1 | Unset, data)

        zinn_ads = _parse_zinn_ads(d.pop("zinn_ads", UNSET))

        _white_label = d.pop("white_label", UNSET)
        white_label: ConnectorBrand | Unset
        if isinstance(_white_label, Unset):
            white_label = UNSET
        else:
            white_label = ConnectorBrand.from_dict(_white_label)

        site_panel = cls(
            plan=plan,
            allowances=allowances,
            plan_links=plan_links,
            cards=cards,
            admin_bar=admin_bar,
            ttl=ttl,
            zinn_ads=zinn_ads,
            white_label=white_label,
        )

        return site_panel
