from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_campaign_ladder_additional_property import AdsCampaignLadderAdditionalProperty


T = TypeVar("T", bound="AdsCampaignLadder")


@_attrs_define
class AdsCampaignLadder:
    """BUILDL3 (gap a) — one account can sell two kinds of thing (hosting judged on a real domain going live, plugins on
    installs), so a campaign can carry its own `business_type` and/or `signals` (the `AdsLadderSignals` shape); the
    account's choice fills whatever it does not set, and a campaign not listed follows the account. Keyed by the
    network's campaign id (digits), at most 500; an empty entry is dropped. `422 badLadderSetting` otherwise.

    """

    additional_properties: dict[str, AdsCampaignLadderAdditionalProperty] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_ladder_additional_property import AdsCampaignLadderAdditionalProperty  # noqa: PLC0415

        d = dict(src_dict)
        ads_campaign_ladder = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AdsCampaignLadderAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        ads_campaign_ladder.additional_properties = additional_properties
        return ads_campaign_ladder

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AdsCampaignLadderAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AdsCampaignLadderAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
