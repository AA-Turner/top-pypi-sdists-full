from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_mode import AdsMode

T = TypeVar("T", bound="AdsModes")


@_attrs_define
class AdsModes:
    """The mode per action class. A class the account never set reads `approve`, except `negatives`, which reads `auto`:
    the audit blocks clear waste (searches that spent the money of a sale or the account's clicks with no conversion,
    off-intent consumer searches and wasteful clusters whose negatives pass the collision guard) by itself, each with
    its 30-day Undo (owner 2026-10-30, WASTEFIX, docs/1006 §36.10a). A stored mode is kept.

        Attributes:
            negatives (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            pauses (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            bids (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            budgets (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            campaigns (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            keywords (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            ads (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            assets (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            audiences (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            conversions (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
            exclusions (AdsMode): `off`, `approve` (a person approves first — the default) or `auto`.
    """

    negatives: AdsMode
    pauses: AdsMode
    bids: AdsMode
    budgets: AdsMode
    campaigns: AdsMode
    keywords: AdsMode
    ads: AdsMode
    assets: AdsMode
    audiences: AdsMode
    conversions: AdsMode
    exclusions: AdsMode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        negatives = self.negatives.value

        pauses = self.pauses.value

        bids = self.bids.value

        budgets = self.budgets.value

        campaigns = self.campaigns.value

        keywords = self.keywords.value

        ads = self.ads.value

        assets = self.assets.value

        audiences = self.audiences.value

        conversions = self.conversions.value

        exclusions = self.exclusions.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "negatives": negatives,
                "pauses": pauses,
                "bids": bids,
                "budgets": budgets,
                "campaigns": campaigns,
                "keywords": keywords,
                "ads": ads,
                "assets": assets,
                "audiences": audiences,
                "conversions": conversions,
                "exclusions": exclusions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        negatives = AdsMode(d.pop("negatives"))

        pauses = AdsMode(d.pop("pauses"))

        bids = AdsMode(d.pop("bids"))

        budgets = AdsMode(d.pop("budgets"))

        campaigns = AdsMode(d.pop("campaigns"))

        keywords = AdsMode(d.pop("keywords"))

        ads = AdsMode(d.pop("ads"))

        assets = AdsMode(d.pop("assets"))

        audiences = AdsMode(d.pop("audiences"))

        conversions = AdsMode(d.pop("conversions"))

        exclusions = AdsMode(d.pop("exclusions"))

        ads_modes = cls(
            negatives=negatives,
            pauses=pauses,
            bids=bids,
            budgets=budgets,
            campaigns=campaigns,
            keywords=keywords,
            ads=ads,
            assets=assets,
            audiences=audiences,
            conversions=conversions,
            exclusions=exclusions,
        )

        ads_modes.additional_properties = d
        return ads_modes

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
