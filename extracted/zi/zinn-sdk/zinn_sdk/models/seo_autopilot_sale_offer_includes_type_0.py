from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotSaleOfferIncludesType0")


@_attrs_define
class SeoAutopilotSaleOfferIncludesType0:
    """What the plan includes each month, read from the tables that fulfil it (`engine/seo_autopilot/plan_includes.py`):
    item -> units a month (e.g. `directory`, `ai_listing`, `keywords`, `guest_post`, `premium_guest_post`, `niche_edit`,
    `pbn_homepage_10`, `pbn_tf30_pack`, `pbn_dr30_70` (high-authority DA/DR network links), `web2_tier2_*`,
    `web2_contextual_tier2_*` (tier 2, pointing at our guest posts only), `press_release_quarterly`, `web2_articles`
    (robot web 2.0 articles a month from month 1: 6/10/15/20 for Boost/Growth/Pro/Authority, owner Option 2),
    `web2_articles_after_ramp` (a month after `web2_ramp_months` months), `web2_ramp_months`, `new_listings`,
    `launch_sites` (our own Launch network sites a month) and `launch_directories` (third-party launch directories a
    month), both inside `new_listings`; AI tiers: `ai_questions_weekly`, `ai_engines`, `competitors`,
    `press_release_every_months`, `brands`) or `true` for a service in the plan (`ai_mention_tracking`, `rank_tracking`,
    `monthly_report`, `anchor_safety`, `competitor_gap`, `indexnow`, `redo_90_days`, `listings_mailbox`, `action_list`).
    Null for a row with no fixed monthly contents (an add-on, an older plan). Readers show the items they know and skip
    the rest.

    """

    additional_properties: dict[str, bool | int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seo_autopilot_sale_offer_includes_type_0 = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():

            def _parse_additional_property(data: object) -> bool | int:
                return cast(bool | int, data)

            additional_property = _parse_additional_property(prop_dict)

            additional_properties[prop_name] = additional_property

        seo_autopilot_sale_offer_includes_type_0.additional_properties = additional_properties
        return seo_autopilot_sale_offer_includes_type_0

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> bool | int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: bool | int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
